"""Компиляция смарт-контрактов"""

from pathlib import Path
import json, solcx

root=Path(__file__).resolve().parents[1]

if not any(str(v) == '0.8.24' for v in solcx.get_installed_solc_versions()):
    import solcx.install
    solcx.install.BINARY_DOWNLOAD_BASE = 'https://binaries.soliditylang.org/{}-amd64/{}'
    solcx.install_solc('0.8.24')

(root/'build').mkdir(exist_ok=True)
for p in (root/'contracts').glob('*.sol'):
    result = solcx.compile_source(
        p.read_text(encoding="utf-8"),
        solc_version='0.8.24',
        output_values=['abi','bin'],
        optimize=True,
        optimize_runs=200,
        evm_version='paris'
    )

    a = result['<stdin>:'+p.stem]
    (root/'build'/f'{p.stem}.json').write_text(
        json.dumps({
            'abi': a['abi'],
            'bytecode': a['bin']
        })
    )
