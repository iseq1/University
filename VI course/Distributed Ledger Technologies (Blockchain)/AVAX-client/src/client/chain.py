import json, os
from pathlib import Path
from uuid import uuid4, UUID
from web3 import Web3, EthereumTesterProvider
from web3.exceptions import TimeExhausted
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent

# Загрузка ABI и байткода скомпилированного контракта.
def artifact(name):
    return json.loads((ROOT / 'build' / f'{name}.json').read_text())

# Клиент для локальной EVM и тестовой сети Avalanche Fuji.
class Chain:

    # Подключение к выбранной сети и определение адреса кошелька.
    def __init__(self, mode='LOCAL'):
        load_dotenv(PROJECT_ROOT / '.env')
        self.mode = mode
        self.key = None
        if mode == 'LOCAL':
            self.w = Web3(EthereumTesterProvider())
            self.owner = self.w.eth.accounts[0]
            self.instance = uuid4().hex
        elif mode == 'FUJI':
            self.w = Web3(Web3.HTTPProvider(os.getenv('FUJI_RPC', 'https://api.avax-test.network/ext/bc/C/rpc'), request_kwargs={'timeout': 30}))
            if self.w.eth.chain_id != 43113:
                raise ValueError('Only Fuji permitted')
            self.key = os.environ['FUJI_PRIVATE_KEY']
            self.owner = self.w.eth.account.from_key(self.key).address
            self.instance = 'fuji'
        else:
            raise ValueError(mode)

    # Отправка транзакции с ожиданием квитанции. value задаётся в wei.
    def send(self, fn, on_hash=lambda h: None, *, value=0):
        if type(value) is not int or value < 0:
            raise ValueError('Invalid transaction value')
        if self.key:
            tx = fn.build_transaction({'from': self.owner, 'value': value, 'chainId': 43113, 'nonce': self.w.eth.get_transaction_count(self.owner, 'pending'), 'gasPrice': self.w.eth.gas_price})
            signed = self.w.eth.account.sign_transaction(tx, self.key)
            h = signed.hash
            on_hash(h.hex())
            self.w.eth.send_raw_transaction(signed.raw_transaction)
        else:
            h = fn.transact({'from': self.owner, 'value': value})
            on_hash(h.hex())
        return self.w.eth.wait_for_transaction_receipt(h, timeout=120)

    # Развёртывание контракта и подключение к его адресу.
    def deploy(self, name='FinanceLedger'):
        if self.mode != 'LOCAL' and name != 'FinanceLedger':
            raise ValueError('Synthetic local only')
        a = artifact(name)
        r = self.send(self.w.eth.contract(abi=a['abi'], bytecode=a['bytecode']).constructor())
        if not r.status:
            raise RuntimeError('Deployment failed')
        return (self.attach(r.contractAddress, name), r)

    # Подключение к уже развёрнутому контракту.
    def attach(self, address, name='FinanceLedger'):
        address = self.w.to_checksum_address(address)
        if not self.w.eth.get_code(address):
            raise ValueError('No contract code')
        return self.w.eth.contract(address=address, abi=artifact(name)['abi'])

    # Область хранения записей: сеть, контракт и владелец.
    def scope(self, c):
        return f'{self.instance}:{self.w.eth.chain_id}:{c.address}:{self.owner}'

    # Преобразование UUID в bytes32 и вычисление ключа записи.
    def ids(self, id):
        raw = UUID(id).bytes.rjust(32, b'\x00')
        key = self.w.keccak(self.w.codec.encode(['address', 'bytes32'], [self.owner, raw]))
        return (raw, key)
