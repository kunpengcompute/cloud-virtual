# Virtualization pvspinlock Feature Guide

<!-- md-trans-meta sourceCommit=9400d80735702c25e93a8d793a4dede2f3723264 translatedAt=2026-11-19T03:37:01.518Z pushedAt=2026-11-19T07:19:50.785Z nl=2 -->

This document describes the virtualization pvspinlock feature. The feature uses a paravirtualized queued spinlock to switch vCPUs waiting for a lock from busy-spinning to sleeping, with targeted wake-up by the hypervisor. This avoids CPU busy-waiting and scheduling latency in overcommitment scenarios. This document is intended for users who need to enable the feature in a KVM virtualization environment.

## Feature Description

### Overview

The Arm qspinlock relies on the Wait For Event (WFE) instruction to implement low-power waiting during spinning inside the guest VM. However, this mechanism has clear drawbacks in a KVM virtualization environment. With the traditional qspinlock implementation, when a guest executes a WFE instruction, it may be treated as a no-op, causing the waiting vCPU to keep busy-spinning; alternatively, the WFE instruction may trap into the hypervisor, which then yields the time slice. However, the woken vCPU may be scheduled to run tasks unrelated to the lock, so the vCPU holding the lock may not release it and wake up the waiting vCPU in time. In overcommitment scenarios, this leads to low CPU efficiency and high scheduling latency, degrading workload performance. To address this, this feature implements a paravirtualized queued spinlock: when the lock holder releases the lock and detects that the vCPU at the head of the queue is in the halted state, it proactively kicks the target vCPU awake via a hypercall instead of passively waiting for the scheduler, so that the waiting vCPU can get a chance to run as soon as possible. The slow path of the guest's queued spinlock is changed from "spinning + cache-coherent memory polling" to "sleeping (WFI) + targeted wake-up by the hypervisor," avoiding many vCPUs spinning on the same lock at the same time, which would cause physical CPU busy-waiting and cache thrashing.

## Environment Requirements

Before enabling this feature, ensure that the hardware and software environments meet the requirements.

**Hardware Requirements**

| Item | Description |
|--|--|
| Processor | - Kunpeng 920 processor <br> - New Kunpeng 920 processor model <br> - Kunpeng 950 processor |

**OS and Software Requirements**

| Item | Version or Description | How to Obtain |
|--|--|--|
| OS | openEuler 24.03 LTS SP4 | [openEuler-24.03-LTS-SP4.iso](https://www.openeuler.openatom.cn/en/download/#openEuler%2024.03%20LTS%20SP4) |
| Host kernel | 6.6.0-180.0.0.159 or later | [Daily build kernel](http://121.36.84.172/dailybuild/EBS-openEuler-24.03-LTS-SP5/rc6_openeuler-2026-11-27-10-08-12/everything/aarch64/Packages/kernel-6.6.0-185.0.0.167.20261126.2a80c778b568.oe2403sp5.aarch64.rpm) |
| Guest kernel | 6.6.0-180.0.0.159 or later | [Daily build kernel](http://121.36.84.172/dailybuild/EBS-openEuler-24.03-LTS-SP5/rc6_openeuler-2026-11-27-10-08-12/everything/aarch64/Packages/kernel-6.6.0-185.0.0.167.20261126.2a80c778b568.oe2403sp5.aarch64.rpm) |
| libvirt | 9.10.0-49 or later (Yum repository) | [Daily build libvirt](http://121.36.84.172/dailybuild/EBS-openEuler-24.03-LTS-SP5/rc6_openeuler-2026-11-27-10-08-12/everything/aarch64/Packages/libvirt-9.10.0-52.oe2403sp5.aarch64.rpm) |
| QEMU | 8.2.0-96 or later (Yum repository) | [Daily build QEMU](http://121.36.84.172/dailybuild/EBS-openEuler-24.03-LTS-SP5/rc6_openeuler-2026-11-27-10-08-12/everything/aarch64/Packages/qemu-8.2.0-99.oe2403sp5.aarch64.rpm) |

## Software Constraints

The guest kernel must support the pvspinlock feature and have the corresponding patch applied.

## Software Installation and Configuration

1. Install the host kernel that supports pvspinlock.

    ```bash
    rpm -ivh kernel-6.6.0-180.0.0.159-xxx.rpm
    ```

2. Install the libvirt, QEMU, and other related software packages.

    ```bash
    yum install -y libvirt qemu edk2-aarch64
    ```

3. Start the libvirtd service.

    ```bash
    systemctl start libvirtd
    ```

4. Configure the VM to enable the pvspinlock feature.

    ```xml
    ...
    <features>
        <acpi/>
        <pvspinlock state='on'/>
        <gic version='3'/>
    </features>
    ```

5. Restart the physical machine and select the kernel that supports the feature.

## Feature Verification

1. Start the VM.

    ```bash
    virsh create <vm_name>.xml --console
    ```

2. Log in to the VM, and check the `dmesg` log to observe whether pvspinlock is enabled.

    ```bash
    dmesg -T | grep 'spinlock'
    ```

    If the output shows `arm-pv: PV qspinlocks enabled`, the feature is successfully enabled.

## Feature Patches

| Component Name | PR Link |
|---------|---------|
| Kernel  | <https://atomgit.com/openeuler/kernel/pull/26044> |
| QEMU    | <https://atomgit.com/openeuler/qemu/pull/2008> |
| libvirt | <https://atomgit.com/openeuler/libvirt/pull/444> |

## Change History

|Version|Date|Description|
|-------|-------|-------|
|01|2026-12-30|This is the first official release.|
