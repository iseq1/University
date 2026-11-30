
// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract FullDataLedger {

    // Данные финансовой операции
    struct Data {
        string kind;
        uint256 amount;
        string currency;
        string category;
        string description;
        string merchant;
        string date;
    }

    // Запись о транзакции в блокчейне
    struct Record {
        address owner;
        uint64 registeredAt;
        Data data;
    }

    // Хранилище записей по уникальным идентификаторам
    mapping(bytes32 => Record) private records;

    // Список идентификаторов записей каждого пользователя
    mapping(address => bytes32[]) private owned;

    uint256 public getTransactionCount;

    // Событие регистрации транзакции
    event TransactionRegistered(
        address indexed owner,
        bytes32 indexed id
    );


    // Регистрация транзакции

    function registerTransaction(
        bytes32 id,
        Data calldata data
    ) external {
        // Формируем уникальный ключ с учетом адреса владельца
        bytes32 key = keccak256(abi.encode(msg.sender, id));

        require(
            id != 0 && records[key].owner == address(0),
            "invalid id"
        );

        // Сохраняем полные данные транзакции в блокчейне
        records[key] = Record(
            msg.sender,
            uint64(block.timestamp),
            data
        );

        owned[msg.sender].push(key);
        getTransactionCount++;

        emit TransactionRegistered(msg.sender, key);
    }


    // Получение транзакции по ключу

    function getTransaction(
        bytes32 key
    ) external view returns (Record memory) {
        require(records[key].owner != address(0), "missing");

        return records[key];
    }
}
