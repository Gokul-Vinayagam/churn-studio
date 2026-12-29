from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata
root = Path(SPECPATH).parent
packages = ['streamlit', 'plotly', 'shap', 'xgboost', 'sklearn']
datas = []
for folder in ['app', 'models', 'data', 'configs', 'reports', 'mlruns', '.streamlit', 'desktop']:
    for p in (root / folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and 'ci' not in p.parts and p.suffix not in ['.pyc', '.log']:
            datas.append((str(p), str(p.parent.relative_to(root))))
for package in packages:
    datas += collect_data_files(package)
datas += copy_metadata('streamlit', recursive=True)
for filename in ['LICENSE', 'README.md']:
    datas.append((str(root / filename), '.'))
hidden = ['churn.features', 'churn.predict', 'churn.explain', 'churn.store', 'churn.monitor', 'plotly.express', 'plotly.graph_objects', 'dotenv', 'tkinter']
for package in ['streamlit', 'sklearn', 'shap']:
    hidden += collect_submodules(package, filter=lambda name: '.tests' not in name)
a = Analysis([str(root / 'desktop/launcher.py')], pathex=[str(root / 'src')], binaries=[], datas=datas, hiddenimports=hidden, module_collection_mode={'shap':'py', 'numba':'py'}, excludes=['pytest', 'IPython', 'notebook', 'torch', 'tensorflow'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='ChurnStudio', debug=False, strip=False, upx=False, console=False, icon=str(root / 'desktop/logo.ico'))
