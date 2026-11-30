
from chain import Chain

chain = Chain("FUJI")
web3 = chain.w

balance = web3.eth.get_balance(chain.owner)

print("Connected:", web3.is_connected())
print("Chain ID:", web3.eth.chain_id)
print("Wallet:", chain.owner)
print("Balance:", web3.from_wei(balance, "ether"), "AVAX")
print("Current block:", web3.eth.block_number)
print("Gas price:", web3.from_wei(web3.eth.gas_price, "gwei"), "Gwei")
print("Nonce:", web3.eth.get_transaction_count(chain.owner))

assert web3.eth.chain_id == 43113

if balance == 0:
    print("WARNING: Wallet has no test AVAX")
else:
    print("SUCCESS: Fuji connection established")
