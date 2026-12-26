# JournalPilot for Windows · Windows 便携版

See [START.txt](START.txt) for bilingual end-user instructions. The launcher runs a bundled, isolated CPython 3.13 x64 process in the same console. It only opens the application on the loopback address in your default browser. Closing that browser tab leaves the console running. Press Enter in the console to stop it.

## Build · 构建

Use Python 3.12+ with certifi and Go 1.24+ (tested with Go 1.27.5). From the project root run

```sh
python windows/build.py
```

The build downloads missing files to an ignored cache. It checks the model against the fixed upstream revision and matches Python and wheels against the SHA-256 digests in [manifest.json](manifest.json). A populated cache can be reused with `--cache PATH`. The Go launcher uses only the standard library. The archive in `dist/` contains the bundled packages' notices, the application license and Go license. Microsoft system runtimes are separate. The manifest pins the wheels for the methods this app uses, including local tokenization. It does not provision the optional model hub or training utilities.

构建可在 macOS 交叉编译。在项目根目录执行上述命令，产物在 `dist/`。依赖缓存和模型齐全后可离线重复打包。构建只复制清单列出的文件，个人目录和自行更新的分区不参与打包。

## Checks · 验证范围

The x64 executable was tested with Wine 11 on an Apple Silicon Mac, using a path with spaces and Chinese characters. Exercises included the offline semantic engine, keyword fallback, subject index, English and Chinese matching, text, DOCX and PDF files, local storage and a clean console exit. The command `JournalPilot.exe --no-browser` prints a private session URL instead of opening a browser. Keep stdin open until the test is complete. Do not record or share that URL. Real Windows desktop behavior, SmartScreen, browser associations and enterprise policies still need native validation.

已在 Mac 上通过 Wine 测试 x64 程序的核心功能和退出。未在实体 Windows 上测试双击、默认浏览器关联、SmartScreen 或单位设备策略。请核对发行校验值，遵守设备安全策略。
