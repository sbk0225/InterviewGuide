# GitNexus 性能补丁合集

> 版本 **1.0.0** · 作者 **Canping Yan** · 适配 gitnexus **1.6.x**

针对超大仓库 `gitnexus analyze` 卡顿的四处补丁，**一起安装、一起恢复**。

| 补丁 | 目标文件 | 作用 |
|------|----------|------|
| Java import | `dist/core/ingestion/languages/java/import-target.js` | import 解析用后缀索引查表，替代全库线性扫描（scope-resolution 提速） |
| Leiden iter | `vendor/leiden/index.cjs` | 让 Leiden 真正遵守 `maxIterations`（上游忽略此参数） |
| Community | `dist/core/ingestion/community-processor.js` | 社区检测的过滤/迭代/分辨率可用环境变量调节 |
| PkgSiblings cap | `dist/core/ingestion/languages/java/package-siblings.js` | Java 同包隐式可见性封顶可用环境变量调节（默认 500 = 上游），调小可砍大包 O(M²)，加速 Resolving types |

## 快速开始

三条命令（`apply` / `restore` / `status`），四个补丁**一起上、一起恢复**。补丁装上后**默认行为与上游一致**，提速要配合环境变量。

### macOS / Linux（bash）

```bash
cd gitnexus-patches
chmod +x apply-gitnexus-patches.sh

# 1) 安装 / 恢复 / 查看
./apply-gitnexus-patches.sh apply     # 四个补丁一起安装（首次自动备份 .gnpatch-orig）
./apply-gitnexus-patches.sh restore   # 四个补丁一起恢复上游原版
./apply-gitnexus-patches.sh status    # 查看补丁与环境变量状态

# 2) 设置调优环境变量（超大 Java 仓，如 personer-server 推荐）
export GITNEXUS_JAVA_MAX_PACKAGE_FILES=350   # 砍大包 O(M²)，加速 Resolving types
export GITNEXUS_MAX_FILE_SIZE=3072           # 收回默认被丢弃的 >512KB 大文件（保正确性，上游自带变量）
export GITNEXUS_LEIDEN_MIN_CONFIDENCE=0.7    # 社区检测：收紧过滤
export GITNEXUS_LEIDEN_MIN_DEGREE=3
export GITNEXUS_LEIDEN_MAX_ITERATIONS=3
# 注意：GITNEXUS_LEIDEN_EDGE_TYPES 建议保持默认，不要收窄

# 3) 重跑分析（正在运行的 analyze 不会热加载，需重跑）[注意修改成自己的仓库目录]
cd ../../personer-server
gitnexus analyze --force --index-only -v
```

- 若目标文件不可写（全局安装在系统目录），用 `sudo` 运行 `apply` / `restore`。

### Windows（PowerShell）

行为与 bash 版一致：

```powershell
cd gitnexus-patches

# 1) 安装 / 恢复 / 查看
powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 apply
powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 restore
powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 status

# 2) 设置调优环境变量
$env:GITNEXUS_JAVA_MAX_PACKAGE_FILES=350
$env:GITNEXUS_MAX_FILE_SIZE=3072
$env:GITNEXUS_LEIDEN_MIN_CONFIDENCE=0.7
$env:GITNEXUS_LEIDEN_MIN_DEGREE=3
$env:GITNEXUS_LEIDEN_MAX_ITERATIONS=3
# 注意：GITNEXUS_LEIDEN_EDGE_TYPES 建议保持默认，不要收窄

# 3) 重跑分析[注意修改成自己的仓库目录]
cd ..\..\personer-server
gitnexus analyze --force --index-only -v
```

- 自动用 `npm root -g` 定位全局 gitnexus（一般在 `%APPDATA%\npm\node_modules\gitnexus`，用户可写，无需管理员）。
- 若自动定位失败，用 `-PkgRoot` 显式指定包目录：
  ```powershell
  .\apply-gitnexus-patches.ps1 apply -PkgRoot "$env:APPDATA\npm\node_modules\gitnexus"
  ```
- 装在受保护目录时，以**管理员身份**运行 PowerShell。

### 通用说明

- 各环境变量的默认值、可调范围与质量影响见下方《环境变量说明》。
- 正在运行的 `analyze` 不会热加载补丁，需停掉后重跑。
- `npm update -g gitnexus` / 重装后需重新 `apply`。
- **版本兼容**：合集面向 gitnexus **1.6.x**（四个补丁均为整文件替换，装到其它版本可能破坏 analyze）。装到其它版本时 `apply` 会拒绝；确认兼容可强制（bash：`GNPATCH_ALLOW_VERSION_MISMATCH=1 ./apply-gitnexus-patches.sh apply`；PowerShell：先 `$env:GNPATCH_ALLOW_VERSION_MISMATCH=1`）。
- 补丁文件本身是 Node 模块，Windows/macOS/Linux 通用；只有安装脚本按平台分 `.sh` / `.ps1`。

## 环境变量说明

不设置时则使用默认设置，如下表。

### 社区检测（Leiden）— 仅图很大（默认 > 1 万符号进入大图模式）时过滤类变量才生效

| 变量 | 默认 | 说明 / 调整方向 |
|------|------|-----------------|
| `GITNEXUS_LEIDEN_MIN_CONFIDENCE` | `0.5` | 大图：丢弃低于此置信度的边。**调大**（如 `0.7`）→ 图更小更快 |
| `GITNEXUS_LEIDEN_MIN_DEGREE` | `2` | 大图：丢弃度数低于此值的节点。**调大**（如 `3`/`5`）→ 图更小更快 |
| `GITNEXUS_LEIDEN_EDGE_TYPES` | `CALLS,EXTENDS,IMPLEMENTS` | 参与聚类的边类型（大小写不敏感）。**建议保持默认**——收窄（如设为 `CALLS`）会让社区划分不再参考继承/实现关系，社区质量下降 |
| `GITNEXUS_LEIDEN_MAX_ITERATIONS` | 大图 `3` / 小图 `0` | Leiden 外层迭代上限，`0`=不限制。**调小**（如 `2`）→ 更快、社区更粗 |
| `GITNEXUS_LEIDEN_RESOLUTION` | 大图 `2` / 小图 `1` | 分辨率，**调大**→ 社区更多更细 |
| `GITNEXUS_LEIDEN_LARGE_SYMBOLS` | `10000` | 超过此符号数才启用上述大图过滤 |

### Java 同包可见性（PkgSiblings cap）

| 变量 | 默认 | 说明 / 调整方向 |
|------|------|-----------------|
| `GITNEXUS_JAVA_MAX_PACKAGE_FILES` | `500` | 「同包免 import 可见性」注入生效的最大包文件数。超过则跳过该包（O(M²) 保护）。**调小**（推荐 `300`~`400`）→ 跳掉更贵的大包、`Resolving types` 更快 |

**调小的影响（务必了解）**：只影响被跳过的大包内、彼此**不写 import** 的同包引用边——这些 CALLS/类型边会解析不到。**不删任何文件/符号**，跨包 import 边、cap 以下的包全部不受影响。别设太低（如 ≤150），会伤及正常业务包（如 `service/impl`）。

> 超大 Java 仓的推荐取值见上方《快速开始》。

分析进度条会打印实际生效的过滤参数，可据此确认变量已生效，例如：

```text
Running Leiden on 120000 nodes, 450000 edges
  (filtered from 400000 symbols; minConf=0.7, minDeg=3, edges=CALLS|EXTENDS|IMPLEMENTS, maxIter=3)...
```

## 质量影响（简要）

- 提高过滤 / 调小迭代 → 社区更粗、更偏「调用簇」，但**符号级 `context` / `impact`（基于 CALLS 边）不受影响**。
- Java import 补丁只加速解析，结果与上游一致（不改图）。
- PkgSiblings cap 调小 → 仅被跳过的大包内「同包免 import」引用边缺失；不删符号，跨包 import 边不受影响。默认 500 时与上游完全一致。

## 其它

- 独立的后缀索引 bench/验证工具在 `tools/java-suffix-bench/`（可选，不参与 analyze）。
- **不含 Worker 超时**：同步 Leiden 仍可能长时间占 CPU，靠过滤缩图 + 迭代上限控制耗时。
