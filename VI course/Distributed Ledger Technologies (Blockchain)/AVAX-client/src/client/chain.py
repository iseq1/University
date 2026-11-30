
import json
import os

from pathlib import Path
from uuid import uuid4, UUID

from web3 import Web3, EthereumTesterProvider
from web3.exceptions import TimeExhausted
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent


def artifact(name):
    """Загрузка ABI и байт-кода скомпилированного смарт-контракта."""
    return json.loads(
        (ROOT / 'build' / f'{name}.json').read_text()
    )


class Chain:
    """
    Клиент для взаимодействия со смарт-контрактами.

    Поддерживает два режима работы:
    LOCAL — локальная тестовая сеть Ethereum;
    FUJI — тестовая сеть Avalanche Fuji.
    """

    def __init__(self, mode='LOCAL'):
        """Инициализация подключения к сети и аккаунта пользователя."""

        load_dotenv(PROJECT_ROOT / ".env")

        self.mode = mode
        self.key = None

        if mode == 'LOCAL':
            # Создаем локальную сеть с тестовыми аккаунтами
            self.w = Web3(EthereumTesterProvider())
            self.owner = self.w.eth.accounts[0]

            # Уникальный идентификатор экземпляра локальной сети
            self.instance = uuid4().hex

        elif mode == 'FUJI':
            # Подключаемся к Avalanche Fuji через RPC
            self.w = Web3(
                Web3.HTTPProvider(
                    os.getenv(
                        'FUJI_RPC',
                        'https://api.avax-test.network/ext/bc/C/rpc'
                    ),
                    request_kwargs={'timeout': 30}
                )
            )

            # Проверяем, что подключение выполнено к тестовой сети Fuji
            if self.w.eth.chain_id != 43113:
                raise ValueError('Only Fuji permitted')

            # Получаем адрес кошелька из приватного ключа
            self.key = os.environ['FUJI_PRIVATE_KEY']
            self.owner = self.w.eth.account.from_key(self.key).address
            self.instance = 'fuji'

        else:
            raise ValueError(mode)


    def send(self, fn, on_hash=lambda h: None):
        """
        Отправка транзакции в блокчейн.

        В режиме FUJI транзакция подписывается приватным ключом,
        в режиме LOCAL используется встроенный тестовый аккаунт.

        Возвращает квитанцию о выполнении транзакции.
        """

        if self.key:
            # Формируем транзакцию с учетом параметров сети
            tx = fn.build_transaction({
                'from': self.owner,
                'chainId': 43113,
                'nonce': self.w.eth.get_transaction_count(
                    self.owner, 'pending'
                ),
                'gasPrice': self.w.eth.gas_price
            })

            # Подписываем транзакцию приватным ключом
            signed = self.w.eth.account.sign_transaction(
                tx, self.key
            )

            h = signed.hash
            on_hash(h.hex())

            # Отправляем подписанную транзакцию в сеть
            self.w.eth.send_raw_transaction(
                signed.raw_transaction
            )

        else:
            # Локальная сеть самостоятельно подписывает транзакцию
            h = fn.transact({
                'from': self.owner
            })

            on_hash(h.hex())

        # Ожидаем включения транзакции в блокчейн
        return self.w.eth.wait_for_transaction_receipt(
            h, timeout=120
        )


    def deploy(self, name='FinanceLedger'):
        """
        Развертывание смарт-контракта в выбранной сети.

        Возвращает экземпляр развернутого контракта
        и квитанцию о транзакции развертывания.
        """

        # Экспериментальные контракты доступны только локально
        if self.mode != 'LOCAL' and name != 'FinanceLedger':
            raise ValueError('Synthetic local only')

        a = artifact(name)

        # Создаем контракт на основе ABI и байт-кода
        r = self.send(
            self.w.eth.contract(
                abi=a['abi'],
                bytecode=a['bytecode']
            ).constructor()
        )

        # Проверяем успешность развертывания
        if not r.status:
            raise RuntimeError('Deployment failed')

        return self.attach(r.contractAddress, name), r


    def attach(self, address, name='FinanceLedger'):
        """
        Подключение к ранее развернутому смарт-контракту
        по его адресу в блокчейне.
        """

        address = self.w.to_checksum_address(address)

        # Проверяем наличие байт-кода контракта по указанному адресу
        if not self.w.eth.get_code(address):
            raise ValueError('No contract code')

        return self.w.eth.contract(
            address=address,
            abi=artifact(name)['abi']
        )


    def scope(self, c):
        """
        Формирование уникального идентификатора контекста работы.

        Учитывает экземпляр сети, Chain ID, адрес контракта
        и адрес текущего пользователя.
        """

        return (
            f'{self.instance}:'
            f'{self.w.eth.chain_id}:'
            f'{c.address}:'
            f'{self.owner}'
        )


    def ids(self, id):
        """
        Преобразование UUID финансовой операции в идентификаторы,
        используемые смарт-контрактом.

        Возвращает исходный идентификатор в формате bytes32
        и уникальный ключ записи с учетом адреса владельца.
        """

        # Дополняем 16-байтовый UUID до 32 байт
        raw = UUID(id).bytes.rjust(32, b'\0')

        # Вычисляем ключ аналогично реализации в Solidity:
        # keccak256(abi.encode(msg.sender, id))
        key = self.w.keccak(
            self.w.codec.encode(
                ['address', 'bytes32'],
                [self.owner, raw]
            )
        )

        return raw, key
