# Virtualization QEMU Memory Usage Optimization User Guide

<!-- md-trans-meta sourceCommit=9673e9e9edf47adfae27fb1f91ed6cf1056e408a translatedAt=2026-11-19T03:36:56.257Z pushedAt=2026-11-19T07:10:07.689Z nl=2 -->

This document describes the virtualization QEMU memory usage optimization. By providing a backing file and having QEMU allocate pflash host memory according to the actual size of the backing file, the optimization reduces the pflash memory usage of the QEMU process to 3 MB. This document is intended for users who create VMs using QEMU on Arm servers.

## Feature Description

### Overview

On Arm servers, when QEMU is used to create VMs, the VIRT_FLASH memory region is fixed at 128 MB and is split into two 64 MB pflash devices: one for storing UEFI firmware code and the other for storing UEFI variables. However, the `QEMU_EFI.fd` and `vars` files built by EDK2 contain only a small amount of valid data, while QEMU still maps and manages these two pflash devices according to the 64 MB geometry. As a result, the QEMU process often consumes more than 128 MB of memory, most of which is invalid zero-filled data.

As memory prices continue to rise, technical optimization is required to reduce the memory overhead of the QEMU process in virtualization scenarios and improve physical memory utilization. This feature provides a 2 MB backing file and modifies QEMU so that it no longer unconditionally allocates and reads 64 MB of host memory for each pflash device. Instead, it allocates memory based on the actual size of the backing file. This reduces the pflash memory usage of the QEMU process to 3 MB.

## Environment Requirements

Before enabling this feature, ensure that the hardware and software environments meet the requirements.

**Hardware Requirements**

| Item | Description |
|--|--|
| Processor | - Kunpeng 920 processor <br> - New Kunpeng 920 processor model <br> - Kunpeng 950 processor |

**Software Requirements**

| Item | Version or Description |
|--|--|
| OS | openEuler 24.03 LTS SP3 |
| libvirt | 9.10.0 (Yum repository) |
| QEMU | 8.2.0-93 or later (Yum repository) |
| EDK2 | 202308-53 (Yum repository) |

## Software Constraints

- To perform VM live migration, both the source and target ends must support this feature.
- Different images and the number of devices attached to a VM affect the baseline memory usage of QEMU.

## Software Installation and Configuration

1. Install the libvirt/QEMU and other related software packages.

    ```bash
    yum install -y libvirt qemu edk2-aarch64
    ```

2. Check the .raw files with the `-2M` and `-1M` suffixes in the `/usr/share/edk2/aarch64/` directory to confirm that the EDK2 version is correct and the installation is successful.

    ```bash
    ls /usr/share/edk2/aarch64/
    ```

    ![Backing file](./figures/en-us_image_backing_file.png)

3. Start the libvirtd service.

    ```bash
    systemctl start libvirtd
    ```

4. Check the libvirtd service status as `enabled` to confirm that the startup is successful.

    ```bash
    systemctl status libvirtd
    ```

    ![libvirtd service status](./figures/en-us_image_libvirtd_status.png)

5. Configure the VM to use a specific backing file.

    ```xml
    <os>
        <type arch='aarch64' machine='virt-8.2'>hvm</type>
        <loader readonly='yes' type='pflash'>/usr/share/edk2/aarch64/QEMU_EFI-pflash-2M.raw</loader>
        <nvram template='/usr/share/edk2/aarch64/vars-template-pflash-1M.raw'>/var/lib/libvirt/qemu/nvram/<vm_name>_VARS.fd</nvram>
        <boot dev='hd'/>
    </os>
    ```

## Feature Verification

1. Start the VM. `<vm_name>` indicates the actual name of the VM defined in the VM XML file.

    ```bash
    virsh create <vm_name>
    ```

2. Obtain the QEMU process ID corresponding to the VM.

    ```bash
    ps -ef | grep qemu
    ```

3. View the memory usage of the QEMU process. It is expected to be less than 40 MB.

    ```bash
    grep -E "^Anonymous:" /proc/<qemu_pid>/smaps_rollup
    ```

    NOTE: `<qemu_pid>` indicates the QEMU process ID. To determine QEMU's baseline memory usage by inspecting anonymous pages, ensure that the VM uses huge pages so that VM memory is not counted as anonymous pages.

## Feature Patches

| Component Name | PR Link |
|---------|---------|
| QEMU    | <https://atomgit.com/src-openeuler/qemu/pull/1367/commit> |
| EDK2    | <https://atomgit.com/src-openeuler/edk2/pull/622/commit> |

## Change History

|Version|Date|Description|
|-------|-------|-------|
|01|2026-12-30|This is the first official release.|
