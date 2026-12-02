// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract FinanceLedger {

    // ==================== Модели данных ====================

    // Статусы финансовой записи
    enum Status {
        ACTIVE,
        REVOKED,
        SUPERSEDED
    }

    // Финансовая запись, хранящаяся в блокчейне
    struct Record {
        address owner;
        bytes32 dataHash;
        uint64 registeredAt;
        Status status;
        bytes32 previousRecordId;
        bytes32 nextRecordId;
    }


    // ==================== Хранилище данных ====================

    // Финансовые записи по уникальному ключу
    mapping(bytes32 => Record) private records;

    // Список ключей финансовых записей каждого пользователя
    mapping(address => bytes32[]) private owned;

    // Общее количество зарегистрированных записей
    uint256 public getTransactionCount;

    // Балансы пользователей в хранилище AVAX (в wei)
    mapping(address => uint256) private deposits;

    // Флаг блокировки для защиты от повторного входа
    bool private locked;


    // ==================== События ====================

    event TransactionRegistered(
        address indexed owner,
        bytes32 indexed id,
        bytes32 dataHash
    );

    event TransactionRevoked(
        address indexed owner,
        bytes32 indexed id
    );

    event TransactionCorrected(
        address indexed owner,
        bytes32 indexed oldId,
        bytes32 indexed newId
    );

    event Deposited(
        address indexed owner,
        uint256 amount
    );

    event Withdrawn(
        address indexed owner,
        uint256 amount
    );


    // ==================== Модификаторы ====================

    // Проверка принадлежности и активности финансовой записи
    modifier onlyActiveOwner(bytes32 key) {
        require(
            records[key].owner == msg.sender &&
            records[key].status == Status.ACTIVE,
            "not active owner"
        );

        _;
    }

    // Защита от повторного входа при выводе средств
    modifier nonReentrant() {
        require(!locked, "reentrant");

        locked = true;
        _;
        locked = false;
    }


    // ==================== Хранилище AVAX ====================

    // Пополнение персонального баланса пользователя
    function deposit() external payable {
        require(msg.value > 0, "zero deposit");

        deposits[msg.sender] += msg.value;

        emit Deposited(msg.sender, msg.value);
    }

    // Вывод средств с персонального баланса
    function withdraw(uint256 amount) external nonReentrant {
        require(
            amount > 0 && deposits[msg.sender] >= amount,
            "invalid amount"
        );

        // Обновляем баланс до выполнения внешнего перевода
        deposits[msg.sender] -= amount;

        // Переводим AVAX на кошелёк пользователя
        (bool success, ) = payable(msg.sender).call{
            value: amount
        }("");

        require(success, "transfer failed");

        emit Withdrawn(msg.sender, amount);
    }

    // Получение баланса конкретного пользователя
    function getDepositBalance(address owner)
        external
        view
        returns (uint256)
    {
        return deposits[owner];
    }

    // Получение общего баланса смарт-контракта
    function getContractBalance()
        external
        view
        returns (uint256)
    {
        return address(this).balance;
    }


    // ==================== Регистрация операций ====================

    // Регистрация одной финансовой операции
    function registerTransaction(
        bytes32 id,
        bytes32 h
    ) external {
        _register(id, h, 0);
    }

    // Внутренний метод регистрации финансовой записи
    function _register(
        bytes32 id,
        bytes32 h,
        bytes32 prev
    ) internal {
        require(id != 0 && h != 0, "zero");

        // Формируем уникальный ключ на основе адреса владельца
        // и идентификатора финансовой операции
        bytes32 key = keccak256(
            abi.encode(msg.sender, id)
        );

        // Проверяем отсутствие записи с таким ключом
        require(
            records[key].owner == address(0),
            "duplicate"
        );

        // Сохраняем хеш финансовых данных и метаданные записи
        records[key] = Record({
            owner: msg.sender,
            dataHash: h,
            registeredAt: uint64(block.timestamp),
            status: Status.ACTIVE,
            previousRecordId: prev,
            nextRecordId: 0
        });

        // Добавляем запись в список операций пользователя
        owned[msg.sender].push(key);

        getTransactionCount++;

        emit TransactionRegistered(msg.sender, key, h);
    }

    // Пакетная регистрация финансовых операций
    function registerBatch(
        bytes32[] calldata ids,
        bytes32[] calldata hashes
    ) external {
        // Размер пакета ограничен 50 записями
        require(
            ids.length > 0 &&
            ids.length <= 50 &&
            ids.length == hashes.length,
            "batch size"
        );

        for (uint256 i = 0; i < ids.length; i++) {
            _register(ids[i], hashes[i], 0);
        }
    }


    // ==================== Получение и проверка данных ====================

    // Проверка существования финансовой записи
    function isRegistered(bytes32 key)
        public
        view
        returns (bool)
    {
        return records[key].owner != address(0);
    }

    // Получение финансовой записи по её ключу
    function getTransaction(bytes32 key)
        external
        view
        returns (Record memory)
    {
        require(isRegistered(key), "missing");

        return records[key];
    }

    // Проверка целостности и активности финансовой записи
    function verifyTransaction(
        bytes32 key,
        bytes32 h
    )
        external
        view
        returns (bool matches, bool active)
    {
        return (
            isRegistered(key) && records[key].dataHash == h,
            isRegistered(key) && records[key].status == Status.ACTIVE
        );
    }

    // Получение списка ключей операций пользователя с пагинацией
    function getOwnerTransactions(
        address owner,
        uint256 offset,
        uint256 limit
    )
        external
        view
        returns (bytes32[] memory result)
    {
        // Ограничиваем количество возвращаемых записей
        require(limit <= 100, "limit");

        uint256 total = owned[owner].length;

        // Если смещение выходит за границы списка,
        // возвращаем пустой массив
        if (offset >= total) {
            return new bytes32[](0);
        }

        // Корректируем размер выборки с учётом остатка записей
        if (limit > total - offset) {
            limit = total - offset;
        }

        result = new bytes32[](limit);

        for (uint256 i = 0; i < limit; i++) {
            result[i] = owned[owner][offset + i];
        }
    }


    // ==================== Управление записями ====================

    // Аннулирование финансовой операции
    function revokeTransaction(bytes32 key)
        external
        onlyActiveOwner(key)
    {
        Record storage record = records[key];

        // Запись сохраняется в блокчейне, но становится неактивной
        record.status = Status.REVOKED;

        emit TransactionRevoked(msg.sender, key);
    }

    // Исправление финансовой операции с сохранением истории
    function correctTransaction(
        bytes32 oldKey,
        bytes32 id,
        bytes32 h
    )
        external
        onlyActiveOwner(oldKey)
    {
        Record storage oldRecord = records[oldKey];

        // Регистрируем новую версию финансовой записи
        _register(id, h, oldKey);

        // Формируем ключ новой записи
        bytes32 newKey = keccak256(
            abi.encode(msg.sender, id)
        );

        // Помечаем предыдущую версию как заменённую
        oldRecord.status = Status.SUPERSEDED;
        oldRecord.nextRecordId = newKey;

        emit TransactionCorrected(
            msg.sender,
            oldKey,
            newKey
        );
    }
}