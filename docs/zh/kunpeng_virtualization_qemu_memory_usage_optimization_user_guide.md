# 虚拟化QEMU内存占用优化 用户指南

本文档介绍虚拟化QEMU内存占用优化，通过提供backing file并让QEMU按backing file实际大小分配pflash宿主内存，将QEMU进程的pflash内存占用减少至3MB，适用于在ARM平台服务器上使用QEMU创建虚拟机的用户。

## 特性描述

### 简介

在ARM平台的服务器上，使用QEMU模拟创建虚拟机时，VIRT_FLASH内存区域的大小被固定为128MB，分为两个64MB的pflash设备：一个用于存放UEFI固件代码，另一个用于存放UEFI变量。但EDK2构建出的QEMU_EFI.fd和vars文件实际有效数据很小，而QEMU仍按照64MB的几何结构来映射和管理这两个pflash设备，导致QEMU进程往往需要占用128MB以上的内存，绝大部分是零填充的无效数据。

当前内存市场价格持续上涨，为降低虚拟化场景QEMU进程的内存开销，提高物理内存利用率，需要通过技术手段优化。本特性通过提供2M的backing file，且修改QEMU不再为每个pflash设备无条件分配并读入64MB宿主内存，而是按backing file实际大小分配，能够将QEMU进程的pflash内存占用减少至3M。

## 环境要求

启用本特性之前，请确认软硬件环境满足要求。

**硬件要求**

| 项目 | 说明 |
|--|--|
| 处理器 | - 鲲鹏920处理器 <br> - 鲲鹏920新型号处理器 <br> - 鲲鹏950处理器|

**软件要求**

| 项目 | 版本或说明 |
|--|--|
| OS | openEuler 24.03 LTS SP3 |
| libvirt | 9.10.0（yum源） |
| QEMU | 8.2.0-93及以上（yum源） |
| edk2 |202308-53（SP4 yum源上，后续回合SP3）|

## 软件约束

- 执行虚拟机热迁移需要源端和目的端均支持该特性。
- 不同的镜像和虚拟机挂载的设备数量的配置会影响QEMU的底噪。

## 软件安装和配置

1. 安装libvirt/QEMU等相关软件包。

    ```bash
    yum install -y libvirt qemu edk2-aarch64
    ```

2. 查看/usr/share/edk2/aarch64/路径下存在后缀带"-2M"和"-1M"的raw文件，确认edk2版本无误且安装成功。

    ```bash
    ls /usr/share/edk2/aarch64/
    ```

    ![backing file](./figures/zh-cn_image_backing_file.png)

3. 启动libvirtd服务。

    ```bash
    systemctl start libvirtd
    ```

4. 查看libvirtd服务状态为enabled，确认启动成功。

    ```bash
    systemctl status libvirtd
    ```

    ![libvirtd服务状态](./figures/zh-cn_image_libvirtd_status.png)

5. 配置虚拟机使用特定的backing file。

    ```xml
    <os>
        <type arch='aarch64' machine='virt-8.2'>hvm</type>
        <loader readonly='yes' type='pflash'>/usr/share/edk2/aarch64/QEMU_EFI-pflash-2M.raw</loader>
        <nvram template='/usr/share/edk2/aarch64/vars-template-pflash-1M.raw'>/var/lib/libvirt/qemu/nvram/<vm_name>_VARS.fd</nvram>
        <boot dev='hd'/>
    </os>
    ```

## 特性验证

1. 启动虚拟机，其中\<vm_name>表示在虚拟机xml文件中定义的虚拟机实际的名称。

    ```bash
    virsh create <vm_name>.xml
    ```

2. 获取虚拟机对应的QEMU进程号。

    ```bash
    ps -ef | grep qemu
    ```

3. 查看QEMU进程的内存占用情况，预期小于40MB。

    ```bash
    grep -E "^Anonymous:" /proc/<qemu_pid>/smaps_rollup
    ```

    注意：\<qemu_pid>表示QEMU进程号，使用查看匿名页的方式判断QEMU底噪，需要保证虚拟机使用大页内存，避免虚拟机内存使用匿名页被统计到。

## 特性补丁

| 组件名称 | PR 链接 |
|---------|---------|
| QEMU    | <https://atomgit.com/src-openeuler/qemu/pull/1367/commit> |
| edk2    | <https://atomgit.com/src-openeuler/edk2/pull/622/commit> |

## 修订记录

|文档版本|发布日期|修改说明|
|-------|-------|-------|
|01|2026-12-30|第一次正式发布。|
