# 单元测试依赖（PowerMock + Mockito 3）

本目录由 **`aispec init`** 随 `ai-sdd-tree` 模板分发：

- **`<tool>/skills/.templates/ai-sdd-tree/lib/unit-test/`** — 技能侧模板副本（供查阅与同步）
- **`.ai-sdd/lib/unit-test/`** — 工作区运行目录（`buildAiSddTree` / `aispec render --ai-sdd-tree` 在首次 init 时创建）

存放单元测试所需的 jar 文件，**仅用于测试编译与运行**，不纳入生产部署包。

## 所需 jar（Java 8）

| jar | 版本 | 下载地址 |
|-----|------|---------|
| mockito-core-3.3.3.jar | 3.3.3（PowerMock 2.0.9 官方依赖版本） | https://repo1.maven.org/maven2/org/mockito/mockito-core/ |
| byte-buddy-1.10.5.jar | 1.10.5 | https://repo1.maven.org/maven2/net/bytebuddy/byte-buddy/ |
| byte-buddy-agent-1.10.5.jar | 1.10.5 | https://repo1.maven.org/maven2/net/bytebuddy/byte-buddy-agent/ |
| objenesis-2.6.jar | 2.6 | https://repo1.maven.org/maven2/org/objenesis/objenesis/ |
| powermock-module-junit4-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-module-junit4/ |
| powermock-module-junit4-common-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-module-junit4-common/ |
| powermock-api-mockito2-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-api-mockito2/ |
| powermock-api-support-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-api-support/ |
| powermock-core-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-core/ |
| powermock-reflect-2.0.9.jar | 2.0.9 | https://repo1.maven.org/maven2/org/powermock/powermock-reflect/ |
| javassist-3.24.0-GA.jar | 3.24.0-GA | https://repo1.maven.org/maven2/org/javassist/javassist/ |
| powermock-module-javaagent-2.0.9.jar | 2.0.9（可选） | https://repo1.maven.org/maven2/org/powermock/powermock-module-javaagent/ |

> 注：本项目 Java 8 + 复杂 static initializer 场景下，采用 PowerMock 2.0.9 + Mockito 3.3.3。
> `run_unit_test.sh` 会将本目录优先加入 classpath，覆盖旧版本。
> 运行前会清理 `/tmp/csf-unit-test/classes`，避免残留的 `mock-maker-inline` 资源污染 MockMaker 选择。

## 手动补全（仅当 jar 缺失时）

正常 `aispec init` 已自带全部 jar。若目录为空或缺少文件，可在 **`.ai-sdd/lib/unit-test/`** 执行：

```bash
cd .ai-sdd/lib/unit-test/
curl -O https://repo1.maven.org/maven2/org/mockito/mockito-core/3.3.3/mockito-core-3.3.3.jar
curl -O https://repo1.maven.org/maven2/net/bytebuddy/byte-buddy/1.10.5/byte-buddy-1.10.5.jar
curl -O https://repo1.maven.org/maven2/net/bytebuddy/byte-buddy-agent/1.10.5/byte-buddy-agent-1.10.5.jar
curl -O https://repo1.maven.org/maven2/org/objenesis/objenesis/2.6/objenesis-2.6.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-module-junit4/2.0.9/powermock-module-junit4-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-module-junit4-common/2.0.9/powermock-module-junit4-common-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-api-mockito2/2.0.9/powermock-api-mockito2-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-api-support/2.0.9/powermock-api-support-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-core/2.0.9/powermock-core-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-reflect/2.0.9/powermock-reflect-2.0.9.jar
curl -O https://repo1.maven.org/maven2/org/javassist/javassist/3.24.0-GA/javassist-3.24.0-GA.jar
curl -O https://repo1.maven.org/maven2/org/powermock/powermock-module-javaagent/2.0.9/powermock-module-javaagent-2.0.9.jar
```
