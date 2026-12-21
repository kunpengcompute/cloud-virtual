# SGI注入亲和性优化 用户指南

本文档介绍鲲鹏950处理器上SGI注入亲和性优化特性的使用。该特性将SGI分发路径中按MPIDR逐个遍历vCPU的查找方式（O(n)）优化为根据ICC_SGI1R_EL1寄存器中的亲和性字段直接计算目标vCPU编号并快速查找（O(1)），适用于需要在鲲鹏950处理器上降低SGI投递延迟的用户。

## 介绍

### 简介

在ARM64 KVM虚拟化中，虚拟机通过写ICC_SGI1R_EL1寄存器向目标vCPU发送SGI（Software Generated Interrupt，软件生成中断）。当Guest发送SGI时，KVM需要在宿主机侧根据亲和性信息计算目标MPIDR，再按照MPIDR遍历所有vCPU逐一匹配，时间复杂度为O(n)。当vCPU数量较多时，每次SGI投递都需要全量遍历，成为性能瓶颈。

SGI注入亲和性优化特性重构了`vgic_v3_dispatch_sgi`函数的非广播分发路径：不再遍历所有vCPU逐个比较MPIDR亲和性，而是直接由ICC_SGI1R_EL1中的Affinity1、Affinity2、Affinity3字段和目标列表位图计算出目标vCPU编号，再通过`kvm_get_vcpu_by_id`直接查找对应的vCPU，将SGI分发路径从O(n)遍历优化为O(1)查找，显著降低SGI投递延迟。

### 功能架构

SGI注入亲和性优化特性由SGI分发路径重构、目标vCPU快速定位和冗余匹配逻辑删除三个部分协同完成。

| 模块 | 功能 |
|--|--|
| SGI分发路径重构（vgic_v3_dispatch_sgi） | 将分发逻辑拆分为广播和非广播两条路径：广播路径遍历所有vCPU并跳过发送方自身，非广播路径按目标列表位图逐位处理。 |
| 目标vCPU快速定位（kvm_get_vcpu_by_id） | 由ICC_SGI1R_EL1的Affinity1、Affinity2、Affinity3字段计算出目标vCPU编号，再通过vCPU索引直接定位，无需遍历匹配MPIDR。 |
| 冗余匹配逻辑删除（match_mpidr） | 删除按MPIDR亲和性逐vCPU比较的match_mpidr函数，去掉SGI分发路径上的全量遍历。 |

典型流程如下。

1. Guest写ICC_SGI1R_EL1寄存器触发SGI分发。
2. KVM解析寄存器中的IRM（广播）位，判断本次分发是广播还是非广播。
3. 广播分发：遍历所有vCPU并跳过发送方自身，逐个投递中断；非广播分发：按目标列表位图逐位处理，由Affinity1、Affinity2、Affinity3字段计算目标vCPU编号。
4. 通过`kvm_get_vcpu_by_id`直接定位目标vCPU，完成中断投递。

## 环境要求

启用本特性之前，请确认软硬件环境满足要求。

**硬件要求**

| 项目 | 说明 |
|--|--|
| 处理器 | 鲲鹏950处理器 |

**软件要求**

| 项目 | 版本或说明                    |
|--|--------------------------|
| OS | openEuler 24.03 LTS SP3 |
| 内核源码基线 | OLK-6.6 6.6.0-164.0.0 及之后 |

## 确认内核已包含SGI优化

SGI注入亲和性优化已合入openEuler OLK-6.6内核主线，自提交`2e8d4e82e2e5`（`KVM: arm64: vgic-v3: Optimize affinity-based SGI injection`）起提供，**无需再合入任何补丁**。

1. 在宿主机上确认当前运行的内核版本。

   ```bash
   uname -r
   ```

   如果当前内核已包含该优化，可直接跳到“使用SGI注入亲和性优化特性”章节验证特性是否生效。

2. 如需自行编译内核，克隆openEuler内核源码并切换到`OLK-6.6`分支。

   ```bash
   git clone https://gitcode.com/openeuler/kernel.git -b OLK-6.6 --depth=1
   cd kernel
   git branch --show-current
   ```

   期望输出。

   ```output
   OLK-6.6
   ```

3. 确认源码中已包含该优化的实现代码。

   ```bash
   grep -n 'kvm_get_vcpu_by_id' arch/arm64/kvm/vgic/vgic-mmio-v3.c
   ```

   期望输出类似如下（行号以实际源码为准）。

   ```output
   1170: struct kvm_vcpu *t_vcpu = kvm_get_vcpu_by_id(kvm, vcpuid);
   ```

   如果没有匹配输出，说明源码基线早于该优化合入的时间点，请更新到包含提交`2e8d4e82e2e5`的内核版本。

## 编译并安装内核

### 编译前准备

开始编译前，请确保系统已安装openEuler内核RPM构建依赖，且构建目录有足够空间保存源码、中间文件和RPM包。可再次确认当前源码状态。

```bash
git status --short
```

### 编译config文件

使用openEuler默认内核配置生成编译所需的.config文件。

```bash
make openeuler_defconfig
```

### 编译RPM

在内核源码根目录执行。构建时间与服务器配置、内核配置和并发数有关。构建完成后，RPM包通常生成在源码目录的上一级目录。

```bash
make binrpm-pkg -j$(nproc)
```

### 安装RPM

1. 根据实际生成的RPM文件名安装新内核包。以下命令仅为示例，请在执行前确认内核RPM包是本次构建产物。

   ```bash
   sudo rpm -ivh <内核rpm名称> --force
   ```

2. 安装完成后，确认已安装的内核。

   ```bash
   rpm -qa | grep '^kernel' | sort
   ```

3. 重启系统使新内核生效。

   ```bash
   sudo reboot
   ```

4. 系统重启后，确认当前运行的内核版本已经切换到新安装版本。

   ```bash
   uname -r
   ```

## 使用SGI注入亲和性优化特性

本特性在内核层面自动生效，无需用户额外配置。安装包含本特性的内核并重启后，KVM虚拟机的SGI分发路径自动使用优化后的快速查找逻辑。

### 验证特性是否生效

1. 确认当前内核版本已更新。

   ```bash
   uname -r
   ```

2. 启动虚拟机。

   ```bash
   virsh start <虚拟机名称> --console
   ```

3. 在虚拟机内触发SGI（如通过`ipistat`或内核调度活动），观察SGI投递延迟是否降低。

4. 可在宿主机上通过ftrace或perf观察`vgic_v3_dispatch_sgi`函数的执行时间是否显著缩短。

## 注意事项

* 本特性仅影响KVM宿主机侧的SGI分发路径，不改变Guest可见行为，对Guest操作系统透明。
* 当GICv4.1硬件IPIv启用时，Guest的SGI由硬件直接处理，不经过KVM软件路径，本优化不会生效。

## 修订记录

|文档版本|发布日期|修改说明|
|-------|-------|-------|
|01|2026-06-30|第一次正式发布。|
|02|2026-12-22|优化已合入OLK-6.6内核主线（6.6.0-164.0.0及之后），删除补丁获取与合入步骤，更新实现说明。|
