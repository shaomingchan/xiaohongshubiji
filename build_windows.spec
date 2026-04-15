# -*- mode: python -*-
# -*- coding: utf-8 -*-
"""
RedInk PyInstaller spec 文件
Windows 单文件打包配置
"""

block_cipher = None

# 需要包含的数据文件
datas = [
    # 配置模板
    ('text_providers.yaml.example', '.'),
    ('image_providers.yaml.example', '.'),
    # 后端源码依赖的数据文件
    ('backend/prompts/*.txt', 'backend/prompts'),
    # uv.lock 不需要打包
]

# 隐藏导入（Flask 和其他依赖可能需要）
hiddenimports = [
    'flask',
    'flask_cors',
    'yaml',
    'requests',
    'pystray',
    'PIL',
    'PIL._imagingtk',
    'PIL.ImageTk',
    'google-auth',
    'google-genai',
    'tenacity',
    'pyyaml',
    'python-dotenv',
]

a = Analysis(
    ['backend/app.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tests',
        '*.pyc',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='RedInk',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    icon='images/redink_icon.ico' if os.path.exists('images/redink_icon.ico') else None,
    versionfile=None,
)
