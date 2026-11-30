
 // SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract FinanceLedger {

    // Возможные статусы записи
    enum Status {
        ACTIVE,
        REVOKED,
        SUPERSEDED
    }

    // Запись о финансовой операции
    struct Record {
        address owner;
        bytes32 dataHash;
        uint64 registeredAt;
        Status status;
        bytes32 previousRecordId;
        bytes32 nextRecordId;
    }

    // Хранилище записей по их уникальным идентификаторам
    mapping(bytes32 => Record) private records;

    // Список идентификаторов записей каждого пользователя
    mapping(address => bytes32[]) private owned;

    uint256 public getTransactionCount;

    // События изменения состояния реестра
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


    // Регистрация транзакции

    function registerTransaction(
        bytes32 id,
        bytes32 h
    ) external {
        _register(id, h, 0);
    }

    function _register(
        bytes32 id,
        bytes32 dataHash,
        bytes32 previousRecordId
    ) internal {
        require(id != 0 && dataHash != 0, "zero");

        // Формируем уникальный ключ с учетом адреса владельца
        bytes32 key = keccak256(abi.encode(msg.sender, id));

        require(records[key].owner == address(0), "duplicate");

        records[key] = Record(
            msg.sender,
            dataHash,
            uint64(block.timestamp),
            Status.ACTIVE,
            previousRecordId,
            0
        );

        owned[msg.sender].push(key);
        getTransactionCount++;

        emit TransactionRegistered(msg.sender, key, dataHash);
    }


    // Пакетная регистрация транзакций (до 50 записей)

    function registerBatch(
        bytes32[] calldata ids,
        bytes32[] calldata hashes
    ) external {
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


    // Получение и проверка записей

    function isRegistered(bytes32 key) public view returns (bool) {
        return records[key].owner != address(0);
    }

    function getTransaction(
        bytes32 key
    ) external view returns (Record memory) {
        require(isRegistered(key), "missing");

        return records[key];
    }

    // Проверяем соответствие хеша и актуальность записи
    function verifyTransaction(
        bytes32 key,
        bytes32 h
    ) external view returns (bool matches, bool active) {
        bool exists = isRegistered(key);

        matches = exists && records[key].dataHash == h;
        active = exists && records[key].status == Status.ACTIVE;

        return (matches, active);
    }

    // Получение записей пользователя с поддержкой пагинации
    function getOwnerTransactions(
        address owner,
        uint256 offset,
        uint256 limit
    ) external view returns (bytes32[] memory result) {
        require(limit <= 100, "limit");

        uint256 total = owned[owner].length;

        if (offset >= total) {
            return new bytes32[](0);
        }

        // Не выходим за границы массива
        if (limit > total - offset) {
            limit = total - offset;
        }

        result = new bytes32[](limit);

        for (uint256 i = 0; i < limit; i++) {
            result[i] = owned[owner][offset + i];
        }

        return result;
    }


    // Отзыв транзакции

    function revokeTransaction(bytes32 key) external {
        Record storage record = records[key];

        require(
            record.owner == msg.sender &&
            record.status == Status.ACTIVE,
            "not active owner"
        );

        // Запись остается в блокчейне, меняется только ее статус
        record.status = Status.REVOKED;

        emit TransactionRevoked(msg.sender, key);
    }


    // Корректировка транзакции

    function correctTransaction(
        bytes32 oldKey,
        bytes32 id,
        bytes32 h
    ) external {
        Record storage oldRecord = records[oldKey];

        require(
            oldRecord.owner == msg.sender &&
            oldRecord.status == Status.ACTIVE,
            "not active owner"
        );

        // Создаем новую запись со ссылкой на предыдущую
        _register(id, h, oldKey);

        bytes32 newKey = keccak256(abi.encode(msg.sender, id));

        // Помечаем старую запись как замененную
        oldRecord.status = Status.SUPERSEDED;
        oldRecord.nextRecordId = newKey;

        emit TransactionCorrected(msg.sender, oldKey, newKey);
    }
}
