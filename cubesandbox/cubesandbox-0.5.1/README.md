# CubeSandbox v0.5.1 用户态性能优化补丁

本目录存放面向 **CubeSandbox v0.5.1**（鲲鹏 ARM64 场景重点受益，兼容 x86_64）的 4 项用户态优化独立补丁。

## 基线信息

- **上游仓库**：`https://github.com/TencentCloud/CubeSandbox`
- **目标基线 Tag**：`v0.5.1`
- **目标基线 Commit**：`a164417f497234a0d787cb328b0ae96480b1569b`

## 补丁列表与来源

4 个补丁修改的源码路径互不重叠，既可按编号顺序全量应用，也可按需单独应用：

| 顺序 | 补丁文件 | 优化内容 | 涉及文件 | 上游 / 内部参考 |
| --- | --- | --- | --- | --- |
| 0001 | `0001-perf-shim-use-hvc0-for-aarch64-guest-console.patch` | ARM64 Guest 控制台由 PL011 串口 `ttyAMA0` 替换为 Virtio 控制台 `hvc0`，消除逐字节 MMIO 陷入开销 | `CubeShim/shim/src/hypervisor/config.rs` | 上游 [TencentCloud/CubeSandbox#1992](https://github.com/TencentCloud/CubeSandbox/pull/1992)（`ba4c0d50`）<br>内部 `boostkit/CubeSandbox!21`（`d700ed39`） |
| 0002 | `0002-perf-vsock-add-epoll-timeout-for-suppressed-kick.patch` | 为 vsock epoll 循环设置 20ms 超时与队列补偿排空，缩短并发新建沙箱时因 kick 抑制导致的首次 vsock 建连/RPC 停顿 | `hypervisor/virtio-devices/src/vsock/device.rs` | 内部 `boostkit/CubeSandbox!14`（`6db89302`） |
| 0003 | `0003-fix-envd-default-isnotfc-to-skip-mmds-lookup.patch` | 默认为 `envd` 传入 `-isnotfc` 参数以跳过不存在的 Firecracker MMDS（`169.254.169.254`）探测，避免 `/init` 延迟或环境变量注入失败 | `docker/cube-entrypoint.sh`<br>`examples/mini-rl-training/envd-inject/Dockerfile`<br>`docs/guide/tutorials/bring-your-own-image.md`<br>`docs/zh/guide/tutorials/bring-your-own-image.md` | 上游 [TencentCloud/CubeSandbox#1232](https://github.com/TencentCloud/CubeSandbox/pull/1232) / Issue [#1231](https://github.com/TencentCloud/CubeSandbox/issues/1231)（`e4c12253`） |
| 0004 | `0004-perf-prefault-backport-arm64-template-prefault-to-v0.5.1.patch` | ARM64 4 KiB 模板启动缺页画像自动采集（`prefault-v2.bin`）与恢复前批量 Stage-2 页表预建（R/W/X 权限保留），需配合内核侧 `[prefault]0001~0020` 补丁使用 | `Cubelet/`、`CubeShim/`、`hypervisor/`（28 个文件） | 内部 `boostkit/CubeSandbox!49`（`81ebd2f8` 回移并加固） |

## 补丁说明与注意事项

1. **`0001`（Virtio 控制台 `hvc0`）**
   - 原因：v0.5.1 在 `aarch64` 上默认配置 `console=ttyAMA0,115200`，Guest 内 PID 1 agent 的标准输出每字节都会触发 PL011 UART 的状态/数据寄存器 MMIO trap，高并发启动沙箱时明显放大 Guest 侧开销。
   - 方案：所有架构统一使用 `console=hvc0`（VMM 侧始终提供 virtio-console，且在 aarch64 上仍保留 PL011 `earlycon` 覆盖早期启动日志）。
   - 注意：内核启动参数仅在新建/启动 VM 时生效，已有的旧模板快照需重建后才会切换为 `console=hvc0`。

2. **`0002`（vsock epoll 20ms 超时补偿）**
   - 原因：高并发新建沙箱时，virtio-vsock 驱动在通知抑制（`used_event`）窗口内可能省略 queue kick；若设备侧刚排空队列，未触发 eventfd 的 TX/RX 请求可能长期滞留（实测可引起约 700ms 级首次建连与 RPC 停顿）。
   - 方案：将 `helper.run(...)` 替换为 `helper.run_with_timeout(..., VSOCK_EPOLL_DRAIN_TIMEOUT_MS, false)`（20ms），并在 `handle_timeout()` 中重扫 TX 队列及待处理 RX 队列，补充无 kick 场景的单元测试。

3. **`0003`（`envd` 默认 `-isnotfc` 跳过 Firecracker MMDS 探测）**
   - 原因：CubeSandbox 使用 `cube-hypervisor` 而非 Firecracker，无 `169.254.169.254` MMDS 服务；`envd` 默认按 Firecracker 模式探测 MMDS，在非公有云/无快失败路由环境下会导致 `/init` 超时、延迟或 `env_vars` 注入失败。
   - 方案：在 `docker/cube-entrypoint.sh` 中自动向 `ENVD_EXTRA_ARGS` 追加 `-isnotfc`，在 `envd-inject/Dockerfile` 入口参数中加入 `-isnotfc`，并同步中英文自定义镜像文档。
   - 注意：基于 `docker/Dockerfile.cube-base` 或自定义镜像构建模板时，需重新构建镜像以生效；若使用自定义启动脚本直接拉起 `envd`，请确保命令行携带 `-isnotfc`。

4. **`0004`（ARM64 模板启动缺页画像采集与 Stage-2 批量预建）**
   - 原因：从快照恢复沙箱时，vCPU 恢复后会因冷页表连续触发大量 Stage-2 缺页异常与权限升级陷入，高并发恢复时放大启动延迟。
   - 方案：在动态配置 `host.memory.prefault_profile: true`（且宿主机为 ARM64 4 KiB 页）时，`AppSnapshot` 模板制作阶段自动通过一次隔离恢复运行采集启动阶段每页的 R/W/X 访问画像并保存为 `snapshot/prefault-v2.bin`；沙箱恢复时 VMM 在 vCPU resume 前通过单次 batch ioctl 批量预建全部记录页表（保留 R/W/X 权限，写预建走 Host CoW 不污染模板内存）。
   - 依赖与边界：
     - **内核前置依赖**：须先为宿主机内核合入本仓库 `kernel/kernel-6.6.0/sandbox_opt/[prefault]0001~0020` 系列补丁；
     - **默认关闭**：`host.memory.prefault_profile` 默认为 `false`，未开启或非 ARM64 4 KiB 宿主机不受影响；
     - **模板需重建**：已有旧模板不含 `prefault-v2.bin` 画像，开启开关后需重新制作模板，缺失或无效画像时自动回退按需缺页；
     - **注意**：在未合入内核侧 Prefault 补丁的 ARM64 4 KiB 宿主机上开启 `host.memory.prefault_profile: true` 会导致模板制作训练失败。

## 应用顺序与方法

1. 获取纯净的 CubeSandbox `v0.5.1` 源码：

   ```shell
   git clone https://github.com/TencentCloud/CubeSandbox.git
   cd CubeSandbox
   git checkout -b v0.5.1-opt v0.5.1
   ```

2. 校验基线 Commit（应为 `a164417f497234a0d787cb328b0ae96480b1569b`）：

   ```shell
   git rev-parse HEAD
   ```

3. 逐一检查补丁兼容性（设 `<PATCH_DIR>` 为本目录绝对路径）：

   ```shell
   for p in \
       0001-perf-shim-use-hvc0-for-aarch64-guest-console.patch \
       0002-perf-vsock-add-epoll-timeout-for-suppressed-kick.patch \
       0003-fix-envd-default-isnotfc-to-skip-mmds-lookup.patch \
       0004-perf-prefault-backport-arm64-template-prefault-to-v0.5.1.patch; do
       git apply --check "${PATCH_DIR}/${p}"
   done
   ```

4. 按编号顺序合入补丁：

   ```shell
   git am \
       "${PATCH_DIR}/0001-perf-shim-use-hvc0-for-aarch64-guest-console.patch" \
       "${PATCH_DIR}/0002-perf-vsock-add-epoll-timeout-for-suppressed-kick.patch" \
       "${PATCH_DIR}/0003-fix-envd-default-isnotfc-to-skip-mmds-lookup.patch" \
       "${PATCH_DIR}/0004-perf-prefault-backport-arm64-template-prefault-to-v0.5.1.patch"
   ```

## 验证方式

1. **补丁完整性与提交历史检查**

   ```shell
   git log --oneline v0.5.1..HEAD
   git diff --stat v0.5.1..HEAD
   ```

2. **单元测试验证**
   - `0001`（`CubeShim` 控制台配置单测）：

     ```shell
     cd CubeShim/shim
     cargo test --lib guest_console_is_virtio_console
     ```

   - `0002`（`hypervisor` vsock 超时排空单测）：

     ```shell
     cd hypervisor
     cargo test -p virtio-devices test_timeout_drains_queues_without_a_kick
     ```

   - `0003`（`cube-entrypoint.sh` 语法检查与参数注入检查）：

     ```shell
     sh -n docker/cube-entrypoint.sh
     ```

   - `0004`（`Cubelet` 与 `vmm` Prefault 单元测试）：

     ```shell
     cd Cubelet
     go test ./pkg/config ./services/cubebox -run 'Prefault|TemplateProfile' -count=1

     cd ../hypervisor
     cargo test -p vmm --features kvm --lib prefault::tests
     ```

3. **构建与运行时验证要点**
   - 重新编译替换 `Cubelet` 与 `containerd-shim-cube-rs`（内嵌 `hypervisor`）并重建模板后，启动新沙箱确认：
     - Guest 内 `/proc/cmdline` 包含 `console=hvc0` 且无 `console=ttyAMA0,115200`；
     - 高并发新建沙箱场景下无因 vsock kick 抑制造成的 ~700ms 长尾建连停顿；
     - 重新构建的模板镜像内 `envd` 进程启动参数包含 `-isnotfc`，`curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:49983/health` 返回 `204`，且带 `env_vars` 的 `/init` 调用无 MMDS 探测超时；
     - 开启 `host.memory.prefault_profile: true` 并配合内核侧 `[prefault]0001~0020` 补丁重建模板后，模板快照目录生成 `prefault-v2.bin`（与 `prefault.sample`），恢复新沙箱时 VMM 日志记录 `applied=<画像页数> skipped=0 first_error=0`。
