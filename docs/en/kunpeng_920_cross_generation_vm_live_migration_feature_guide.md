# Kunpeng 920 Cross-Generation VM Live Migration User Guide<a name="EN-US_TOPIC_0000002521252894"></a>

<!-- md-trans-meta sourceCommit=e3eb4b13ae85043174c13693a16f04bd659b10bb translatedAt=2026-11-06T08:17:07.152Z pushedAt=2026-11-09T01:53:23.128Z nl=2 -->

This document describes unidirectional cross-generation live migration of VMs from a Kunpeng 920 processor to a new Kunpeng 920 processor model, covering BIOS configuration, kernel and QEMU compilation and installation, bridge setup, and live migration function and performance tests. It is intended for O&M personnel performing cross-generation live migration on openEuler 24.03 LTS SP1.

## Feature Description<a name="EN-US_TOPIC_0000002549771341"></a>

### Introduction<a name="EN-US_TOPIC_0000002549891359"></a>

This document details the procedure for performing unidirectional cross-generation live migration of VMs from a Kunpeng 920 processor to a new Kunpeng 920 processor model on a Kunpeng server running the openEuler OS.

VM live migration allows a VM to be migrated from one physical host to another without interrupting the VM operation. The key benefit of cross-generation live migration lies in its ability to maintain VM operation and service continuity during hardware upgrades by supporting migration between different hardware generations. In practice, successful implementation typically requires sufficient compatibility between source and target hardware platforms, and hardware discrepancy tolerance at the VM OS and application layers. While technically challenging, this capability significantly enhances operational flexibility for data centers and cloud services by ensuring continuous service availability.

### Other Information<a name="EN-US_TOPIC_0000002518251592"></a>

Before configuring this feature, learn about the constraints and application scenarios of VM live migration.

**Specifications<a name="section186211624175715"></a>**

Supported VM specifications include but are not limited to 2 vCPUs with 8 GB memory, 4 vCPUs with 8 GB memory, 4 vCPUs with 16 GB memory, 8 vCPUs with 16 GB memory, 16 vCPUs with 32 GB memory, and 32 vCPUs with 64 GB memory.

**Version Requirements<a name="section1625164615574"></a>**

- Supported versions: Only kernel 6.6.0 and QEMU 8.2.0 are supported.
- License requirement: none.

**Constraints<a name="section3897196125818"></a>**

The application environment must meet the hardware and software requirements.

**Application Scenarios<a name="section49961711506"></a>**

VM live migration applies to load balancing, hardware maintenance, and disaster recovery (DR) high availability (HA) scenarios. It dynamically adjusts VM distribution to prevent a single physical host from being overloaded and improve resource utilization. VMs can be migrated without interrupting services to facilitate the maintenance or upgrade of the source host. In addition, when a host is faulty or its performance deteriorates, VMs can be quickly migrated to ensure service continuity.

## Installation and Usage<a name="EN-US_TOPIC_0000002549771343"></a>

### Environment Requirements<a name="EN-US_TOPIC_0000002549891357"></a>

This document provides guidance based on the openEuler OS. Before performing operations, ensure that your hardware and software meet the requirements.

**Hardware Requirements<a name="section26241127"></a>**

[**Table 1**](#hardware-requirements) lists the hardware requirements.

**Table 1** Hardware requirements<a id="hardware-requirements"></a>

|Item|Description|
|--|--|
|Source processor|Kunpeng 920|
|Target processor|New Kunpeng 920 processor model|

**iBMC and BIOS Version Requirements<a name="section4793193042413"></a>**

[**Table 2**](#ibmc-and-bios-version-requirements) lists the iBMC and BIOS version requirements.

**Table 2** iBMC and BIOS version requirements<a id="ibmc-and-bios-version-requirements"></a>

|Item|Version|
|--|--|
|Source iBMC|V3.03 or later|
|Source BIOS|V5.29 or later|
|Target iBMC|V5.0 or later|
|Target BIOS|V20.0 or later|

**OS and Software Requirements<a name="section153345522323"></a>**

[**Table 3**](#os-and-software-requirements) lists the OS and software requirements.

**Table 3** OS and software requirements<a id="os-and-software-requirements"></a>

|Item|Version|How to Obtain|
|--|--|--|
|OS|openEuler 24.03 LTS SP1|[openEuler 24.03 LTS SP1 ISO image](https://dl-cdn.openeuler.openatom.cn/openEuler-24.03-LTS-SP1/ISO/aarch64/openEuler-24.03-LTS-SP1-aarch64-dvd.iso)|
|Kernel|6.6.0-72|Source code: [kernel source code repository (6.6.0-72.0.0 branch)](https://gitcode.com/openeuler/kernel/tree/6.6.0-72.0.0)<br>Patch: [kernel patch repository (kernel-6.6.0)](https://gitcode.com/boostkit/cloud-virtual/tree/master/kernel/kernel-6.6.0)|
|libvirt|9.10.0|Install it using a Yum repository.|
|QEMU|8.2.0|Source code: [QEMU source code repository (qemu-8.2.0 branch)](https://gitcode.com/openeuler/qemu/tree/qemu-8.2.0)<br>Patch: [QEMU patch repository (qemu-8.2.0)](https://gitcode.com/boostkit/cloud-virtual/tree/master/qemu/qemu-8.2.0)|
|Redis|6.2.7|Install it using a Yum repository.|
|Nginx|1.24.0|Install it using a Yum repository.|
|Perf|6.6.0-89.0.0.94|Install it using a Yum repository.|

### Configuring the BIOS<a name="EN-US_TOPIC_0000002518411504"></a>

#### Configuring the Source Server BIOS<a name="EN-US_TOPIC_0000002549771345"></a>

To ensure SSBS feature consistency between the source and target servers, upgrade the source server BIOS and firmware to the versions required by this document and configure the BIOS settings of the source Kunpeng 920 server to enable SSBS.

1. Restart the source physical machine and go to the BIOS page.
2. Set `SSBS Support` under `Advanced` > `Performance Config` to `Enabled`.

    ![BIOS Advanced > Performance Config page, showing where to set SSBS Support to Enabled](figures/en-us_image_0000002549771353.png)

#### Configuring the Target Server BIOS<a name="EN-US_TOPIC_0000002518411502"></a>

The Kunpeng 920 server does not support GICv4.1 and the system counter frequency is limited to 100 MHz. Therefore, you need to modify the BIOS options of the target Kunpeng 920 new model server.

1. Restart the target physical machine and go to the BIOS page.
2. Set `GIC Version` under `Advanced` > `Processor Configuration` to `4.0`.

    ![BIOS Advanced > Processor Configuration page, showing where to set GIC Version to 4.0](figures/en-us_image_0000002518411512.png)

3. Set `SysCount Frequency` under `Advanced` > `MISC Configuration` to `100MHz`.

    ![BIOS Advanced > MISC Configuration page, showing where to set SysCount Frequency to 100MHz](figures/en-us_image_0000002518251602.png)

### Compiling and Installing the Server Kernel<a name="EN-US_TOPIC_0000002518251594"></a>

Install openEuler 24.03 LTS SP1 on both the source Kunpeng 920 server and the target Kunpeng 920 new model server, and compile and install the customized kernel 6.6.

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>
>- The feature installation involves system file modification. By default, all operations during the installation are performed by the `root` user. If you are a non-`root` user, ensure that you have corresponding permissions.
>- Modify paths and file names involved in the kernel compilation and installation as required.
>- Configure the Yum repository in advance.

1. Install the dependencies required for kernel compilation.

    ```bash
    yum -y install rpm-build openssl-devel bc rsync gcc gcc-c++ flex bison m4 git glib2-devel spice-protocol zlib-devel libffi-devel libgcrypt-devel libnfs-devel libiscsi-devel libseccomp-devel libaio-devel libcap-ng-devel librados2-devel librbd1-devel libfdt-devel libpng-devel spice-server-devel numactl-devel dwarves elfutils-libelf-devel ncurses-devel cmake make liburing-devel ninja-build
    ```

2. Obtain the open-source code of the kernel and go to tag `6.6.0-72.0.0`.

    ```bash
    cd /home
    git clone https://gitee.com/openeuler/kernel.git
    cd kernel
    git checkout 6.6.0-72.0.0
    git switch --detach 5f2e69404ccc6b0a60f370b25310213b19b657c1
    ```

3. Obtain the kernel patch and apply the patch to the open-source code.

    ```bash
    cd /home
    git clone https://gitee.com/kunpeng_compute/boostkit_-virtualization.git
    cp /home/boostkit_-virtualization/tools/[live-migration]apply_patches.py /home/kernel/
    cd /home/kernel
    python3 [live-migration]apply_patches.py /home/boostkit_-virtualization/kernel/kernel-6.6.0
    ```

4. Copy the current system configuration file as the compilation configuration file and modify it as follows:

    ```bash
    cp /boot/config-6.6.0-72.0.0.76.oe2403sp1.aarch64 .config
    vim .config
    CONFIG_SYSTEM_TRUSTED_KEYS=""
    ```

5. Generate the compilation configuration. After the execution is successful, exit directly.

    ```bash
    make menuconfig
    ```

6. Compile the kernel.

    ```bash
    make binrpm-pkg -j
    ```

7. Install the kernel and update the boot file.

    >![](public_sys-resources/icon-note.gif) **NOTE:** 
    >Modify the path where the compiled RPM package is located as required.

    ```bash
    rpm -ivh /root/rpmbuild/RPMS/aarch64/kernel-6.6.0-1.aarch64.rpm --force
    grub2-mkconfig -o /boot/efi/EFI/openEuler/grub.cfg
    ```

8. Modify the kernel startup parameters.

    ```bash
    vi /boot/efi/EFI/openEuler/grub.cfg
    ```

    Add the following content to the startup parameters of the newly installed kernel.

    ![New kernel startup parameter in grub.cfg, with options such as arm64.nopauth and iommu.passthrough added](figures/en-us_image_0000002549771349.png)

    ```text
    arm64.nopauth console=tty0 selinux=0 iommu.passthrough=1 pci=realloc
    ```

    Set the new kernel as the default boot kernel and check whether the setting is successful.

    ```bash
    grub2-set-default "openEuler (6.6.0+) 24.03 (LTS-SP1)"
    grub2-editenv list
    ```

    ![Output of the grub2-editenv list command, showing the default boot kernel as openEuler (6.6.0+) 24.03 (LTS-SP1)](figures/en-us_image_0000002518251600.png)

9. Restart the system, enter the BMC, and switch to the new kernel.

    ```bash
    reboot
    ```

### Compiling and Installing QEMU<a name="EN-US_TOPIC_0000002518411500"></a>

Compile and install the customized QEMU 8.2.0 on both the source Kunpeng 920 server and the target Kunpeng 920 new model server.

1. Obtain the open-source code of QEMU and go to branch `qemu-8.2.0`.

    ```bash
    cd /home
    git clone https://gitee.com/openeuler/qemu.git
    cd qemu
    git switch qemu-8.2.0
    git switch --detach 5830dea26e69c47c9ec46d12662c24d1c4ac8436
    ```

2. Obtain the QEMU patch and apply the patch to the open-source code.

    ```bash
    cd /home
    git clone https://gitee.com/kunpeng_compute/boostkit_-virtualization.git
    cp /home/boostkit_-virtualization/tools/[live-migration]apply_patches.py /home/qemu/
    cd /home/qemu
    python3 [live-migration]apply_patches.py /home/boostkit_-virtualization/qemu/qemu-8.2.0
    ```

3. Configure QEMU compilation options.

    ```bash
    mkdir build
    cd build
    ../configure --prefix=/usr/local/qemu-8.2.0 --disable-werror --enable-spice --enable-spice-protocol --target-list=aarch64-softmmu --cc="gcc" --extra-cflags="-Wno-error" --disable-docs --enable-virtfs --enable-numa --enable-kvm
    ```

4. Compile and install QEMU. If the compilation fails, see the important notes at the end of this document.

    ```bash
    make -j && make install
    ```

### Installing libvirt<a name="EN-US_TOPIC_0000002518251590"></a>

Use Yum to install libvirt on both the source and target servers.

```bash
yum -y install libvirt edk2-aarch64.noarch
```

### Modifying the System and libvirt Configurations<a name="EN-US_TOPIC_0000002518251596"></a>

**Modifying System Configurations<a name="section4375102616228"></a>**

>![](public_sys-resources/icon-note.gif) **NOTE:** 
>
>- Change the IP address and host name as required.
>- Before modifying the configurations, disable the security protection measures of the source and target physical machines.

1. On the source and target physical machines, modify the `/etc/selinux/config` file as follows and restart to disable SELinux.

    ```bash
    SELINUX=disabled
    ```

2. Disable the firewall on the target physical machine.

    ```bash
    systemctl stop firewalld
    ```

3. Change the host name of the target physical machine.

    ```bash
    hostname target
    ```

4. Modify the `/etc/hosts` file on the source physical machine and add the IP address and host name of the target physical machine. The IP address must be the same as that used in the migration command.

    ```bash
    XXX.XXX.XXX.XXX target
    ```

**Modifying libvirt Configurations<a name="section1807451083"></a>**

Modify the `/etc/libvirt/libvirtd.conf` file on the target physical machine to enable libvirt to monitor the VM status during live migration. libvirt will listen on port 16509 on all network interfaces through TCP.

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>The following configurations are usually used in development and test environments or scenarios with low security requirements. For enhanced security, further configurations are needed for aspects like the listening address, authentication, and encryption protocols.

1. Modify the `/etc/libvirt/libvirtd.conf` file on the target server to enable libvirt to monitor the VM status during live migration.

    ```conf
    listen_tls = 0
    listen_tcp = 1
    tcp_port = "16509"
    listen_addr = "0.0.0.0"
    auth_tcp = "none"
    ```

2. Restart the libvirtd service to enable listening.

    ```shell
    systemctl stop libvirtd 
    systemctl enable --now libvirtd-tcp.socket
    systemctl daemon-reload
    systemctl restart libvirtd
    ```

### Setting Up the Network Bridge<a name="EN-US_TOPIC_0000002549771347"></a>

In this test environment, Kunpeng 920 cross-generation VM live migration uses the Linux bridge for network communication.

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>
>- You need to configure a network bridge for both the source and target physical machines.
>- If the source and target physical machines are directly connected via NICs, you do not need to configure the gateway.
>- The network bridge name of the source physical machine must be the same as that of the target.
>- The source and target physical machines must be in the same network segment.
>- The IP address of the VM must be in the same network segment as that of the network bridge.

1. Create a network bridge interface.

    ```bash
    brctl addbr <Network_bridge_name>
    ```

2. Bind the NIC.

    If the NIC has an IP address, clear the IP address.

    ```bash
    ip addr flush dev <NIC_name>
    ```

    Bind the NIC to the network bridge.

    ```bash
    ip link set <NIC_name> master <Network_bridge_name>
    ```

3. Start the interface.

    ```bash
    sudo ip link set <Network_bridge_name> up
    sudo ip link set <NIC_name> up
    ```

4. Check whether the binding is successful.

    ```bash
    brctl show
    ```

    If the binding is successful, the following information is displayed:

    ![Output of the brctl show command, listing the newly created bridge name and its bound physical NIC](figures/en-us_image_0000002549891365.png)

    >![](public_sys-resources/icon-notice.gif) **NOTICE:** 
    >bridge-utils must be installed.

5. Configure the IP address and gateway of the network bridge.

    ```bash
    ip addr add <IP_address> dev <Network_bridge_name>
    ip route add default via <Gateway_IP_address> dev <Network_bridge_name>
    ```

6. Modify the VM XML file to bind the network bridge.

    ```xml
    virsh edit <VM_name>
    <interface type='bridge'>
      <mac address='<MAC_address>'/>
      <source bridge='<Network_bridge_name>'/>
      <model type='virtio'/>
      <address type='pci' domain='0x0000' bus='0x0b' slot='0x00' function='0x0'/>
    </interface>
    ```

    The command for configuring the IP address is as follows:

    ```bash
    ip addr add <IP_address> dev <Virtual_NIC_name>
    ```

7. Test the connectivity.

    On the target physical machine, run the following command to check whether the VM network is normal. If the network connection is normal, the network is successfully set up.

    ```bash
    ping <Virtual_NIC_IP_address>
    ```

### Configuring the XML File of the Source VM<a name="EN-US_TOPIC_0000002549891363"></a>

The following uses a VM with 4 vCPUs and 8 GB memory as an example. Modify the XML file of the source VM as follows:

1. Edit the XML file of the source VM.

    ```bash
    virsh edit <VM_name>
    ```

2. Specify the path to the QEMU binary file used for VM startup.

    ```xml
    <emulator>/usr/local/qemu-8.2.0/bin/qemu-system-aarch64</emulator>
    ```

3. Modify the QEMU startup parameters to unify the vCPU features, number of PMU counters, types of PMU statistical events, and Errata management.

    ```xml
     <domain type='kvm' xmlns:qemu='http://libvirt.org/schemas/domain/qemu/1.0'>
       <qemu:commandline>
          <qemu:arg value='-cpu'/>
          <qemu:arg value='host,SYSREG_ID_AA64PFR0_EL1_CSV3=0x0,SYSREG_ID_AA64PFR0_EL1_CSV2=0x0,SYSREG_ID_AA64PFR0_EL1_DIT=0x0,SYSREG_ID_AA64PFR0_EL1_AMU=0x0,SYSREG_ID_AA64PFR0_EL1_SEL2=0x0,SYSREG_ID_AA64PFR0_EL1_SVE=0x0,SYSREG_ID_AA64PFR0_EL1_RAS=0x1,SYSREG_ID_AA64PFR0_EL1_GIC=0x1,SYSREG_ID_AA64PFR1_EL1_BT=0x0,SYSREG_ID_AA64PFR1_EL1_BT=0x0,SYSREG_ID_AA64ISAR0_EL1_RNDR=0x0,SYSREG_ID_AA64ISAR0_EL1_TLB=0x0,SYSREG_ID_AA64ISAR0_EL1_TS=0x0,SYSREG_ID_AA64ISAR0_EL1_SM4=0x0,SYSREG_ID_AA64ISAR0_EL1_SM3=0x0,SYSREG_ID_AA64ISAR0_EL1_SHA3=0x0,SYSREG_ID_AA64ISAR0_EL1_SHA2=0x1,SYSREG_ID_AA64ISAR1_EL1_I8MM=0x0,SYSREG_ID_AA64ISAR1_EL1_DGH=0x0,SYSREG_ID_AA64ISAR1_EL1_BF16=0x0,SYSREG_ID_AA64ISAR1_EL1_SPECRES=0x0,SYSREG_ID_AA64ISAR1_EL1_SB=0x0,SYSREG_ID_AA64ISAR1_EL1_FRINTTS=0x0,SYSREG_ID_AA64ISAR1_EL1_LRCPC=0x0,SYSREG_ID_AA64ISAR1_EL1_DPB=0x1,SYSREG_ID_AA64MMFR0_EL1_ECV=0x0,SYSREG_ID_AA64MMFR0_EL1_TGRAN4_2=0x0,SYSREG_ID_AA64MMFR0_EL1_TGRAN64_2=0x0,SYSREG_ID_AA64MMFR0_EL1_TGRAN16_2=0x0,SYSREG_ID_AA64MMFR1_EL1_TWED=0x0,SYSREG_ID_AA64MMFR1_EL1_HPDS=0x1,SYSREG_ID_AA64MMFR2_EL1_E0PD=0x0,SYSREG_ID_AA64MMFR2_EL1_EVT=0x0,SYSREG_ID_AA64MMFR2_EL1_BBM=0x0,SYSREG_ID_AA64MMFR2_EL1_TTL=0x0,SYSREG_ID_AA64MMFR2_EL1_FWB=0x0,SYSREG_ID_AA64MMFR2_EL1_IDS=0x0,SYSREG_ID_AA64MMFR2_EL1_AT=0x0,SYSREG_ID_AA64MMFR2_EL1_ST=0x0,SYSREG_ID_AA64MMFR2_EL1_CCIDX=0x0,SYSREG_ID_AA64MMFR2_EL1_IESB=0x0,SYSREG_ID_AA64DFR0_EL1_PMUVer=0x4,SYSREG_ID_AA64DFR0_EL1_DebugVer=0x8,SYSREG_ID_AA64ZFR0_EL1_F64MM=0x0,SYSREG_ID_AA64ZFR0_EL1_F32MM=0x0,SYSREG_ID_AA64ZFR0_EL1_I8MM=0x0,SYSREG_ID_AA64ZFR0_EL1_BF16=0x0'/>
          <qemu:arg value='-machine'/>
          <qemu:arg value='pmcr-n=8,denied-events-type.0=bus-cycles,denied-events-type.1=l1i-cache-lmiss,denied-events-type.2=l3d-cache-allocate,denied-events-type.3=l3d-cache-refill,denied-events-type.4=l3d-cache,denied-events-type.5=l1d-cache-lmiss-rd,denied-events-type.6=op-spec,denied-events-type.7=stall,denied-events-type.8=stall-slot-backend,denied-events-type.9=stall-slot-frontend,denied-events-type.10=stall-slot,denied-events-type.11=ldst-align-lat,denied-events-type.12=ld-align-lat,denied-events-type.13=st-align-lat,x-target-impl-cpus=0x481fd010:0x0-0x480fd020:0x0'/>
       </qemu:commandline>
    ```

## Live Migration Test<a name="EN-US_TOPIC_0000002549891361"></a>

### Testing Functions<a name="EN-US_TOPIC_0000002518411506"></a>

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>To install software on the VM, you need to configure the Yum repository in advance.

**Installing Redis<a name="section7262191845011"></a>**

Redis is used only to verify service continuity during live migration. You can use any Redis version. The following uses 6.2.7 as an example, which is the version provided by the Yum repository. Run the following command on the VM to install it:

```bash
yum install -y redis6
```

**Installing Perf<a name="section11529195313920"></a>**

Perf is a system performance analysis tool. It is used to verify the live migration of VM PMU events. You can use the version provided by the Yum repository. Run the following command on the VM to install it:

```bash
yum install -y perf
```

**Testing the Live Migration Function<a name="section656254144515"></a>**

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>If the VM drive image is not stored on a shared storage device, copy the VM drive image to the same directory on the target physical machine in advance.

1. Start the source VM.

    ```bash
    virsh start <VM_name> --console
    ```

2. Modify the Redis configuration file `/etc/redis/redis.conf`.

    ```bash
    bind <VM_NIC_IP_address>
    protected-mode no
    daemonize no
    ```

3. Disable the VM firewall and start Redis.

    ```bash
    systemctl stop firewalld
    systemctl start redis
    ```

4. Enable PMU event collection. The number and types of events can be customized based on the chip support. The following uses the collection of 10 events as an example.

    ```bash
    perf stat -e branches,branch-misses,cache-misses,cache-references,cycles,instructions,alignment-faults,bpf-output,cgroup-switches,cpu-clock
    ```

5. Initiate the stress test from the Redis client.

    ```bash
    redis-benchmark -h <VM_IP_address> -n 10000000 -c 1000 -r 10000000  -t get -p 6379 --threads 20
    ```

6. Perform VM live migration on the source physical machine.

    ```bash
    virsh migrate --verbose --persistent --live --unsafe <VM_name> qemu+tcp://<IP_address_of_the_target_physical_machine>/system
    ```

7. Verify that the migration process completes successfully, ensuring that the progress bar reaches 100% and the process terminates without error information.

    ![Terminal output of the virsh migrate live migration process during the function test, indicating that the process ends normally after the progress bar reaches 100%](figures/en-us_image_0000002549771351.png)

8. After the migration is complete, access the VM on the target physical machine, press `Ctrl` + `C` to interrupt the perf collection process, and check whether the perf program outputs the following information:

    ![Output of the perf stat collection result after migration is complete, listing each performance event count and the statistics duration](figures/en-us_image_0000002549891367.png)

9. After the migration is complete, check whether the stress test can be completed normally on the client physical machine and whether it outputs the final requests per second (RPS) result.

    ![Output after the redis-benchmark stress test is complete, showing the final RPS](figures/en-us_image_0000002518411510.png)

### Testing Performance<a name="EN-US_TOPIC_0000002518411508"></a>

**Installing Nginx<a name="section7262191845011"></a>**

Nginx is used only to verify service continuity during live migration. You can use any Nginx version. The following uses 1.24.0 as an example, which is the version provided by the Yum repository. Run the following command on the VM to install it:

```bash
yum install -y nginx
```

**Installing Wrk<a name="section207631924185917"></a>**

Wrk is the Nginx client stress test software. You can use any version. The following uses 4.2.0 as an example to describe how to install the software.

1. Install the wrk-4.2.0 in the client physical machine.

    ```bash
    yum install wrk
    ```

2. Run the following command:

    ```bash
    wrk -v
    ```

    If information similar to the following is displayed, wrk is successfully installed.

    ![Output of the wrk -v command, showing the wrk version number to confirm successful installation](figures/en-us_image_0000002518411516.png)

**Testing the Live Migration Performance<a name="section656254144515"></a>**

>![](public_sys-resources/icon-notice.gif) **NOTICE:** 
>If the VM drive image is not stored on a shared storage device, copy the VM drive image to the same directory on the target physical machine in advance.

1. Start the source VM.

    ```bash
    virsh start <VM_name> --console
    ```

2. Generate a self-signed certificate for testing.

    ```bash
    mkdir -p /etc/nginx/ssl
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout /etc/nginx/ssl/server.key \
      -out /etc/nginx/ssl/server.crt \
      -subj "/CN=localhost"
    ```

3. Modify the Nginx configuration file `/etc/nginx/nginx.conf`.

    ```conf
    server {
        listen 20000 ssl;
        server_name localhost;
    
        ssl_certificate     /etc/nginx/ssl/server.crt;
        ssl_certificate_key /etc/nginx/ssl/server.key;
    
        ssl_protocols       TLSv1.2 TLSv1.3;
        ssl_ciphers         HIGH:!aNULL:!MD5;
        ssl_prefer_server_ciphers on;
    
        location / {
            root   /usr/share/nginx/html;
            index  index.html index.htm;
        }
    }
    
    ```

4. Disable the VM firewall and start Nginx.

    ```bash
    systemctl stop firewalld
    setenforce 0
    systemctl start nginx
    ```

5. Initiate the stress test from the Nginx client and start the ping test.

    ```bash
    wrk -H "Connection: Close" -c 800 -t 100 -d 120s https://<VM_IP_address>:20000/index.html
    ping -i 0.01 <VM_IP_address>
    ```

6. Perform VM live migration on the source physical machine.

    ```bash
    virsh migrate --verbose --persistent --live --unsafe <VM_name> qemu+tcp://<IP_address_of_the_target_physical_machine>/system
    ```

7. Verify that the migration process completes successfully, ensuring that the progress bar reaches 100% and the process terminates without error information.

    ![Migration progress and completion output of virsh migrate when wrk stress testing and ping run in parallel during performance testing](figures/en-us_image_0000002549771357.png)

8. After the migration is complete, check whether the stress test can be completed normally on the client physical machine and whether it outputs the final RPS result.

    ![Result output after the wrk stress test is complete, showing RPS and latency statistics](figures/en-us_image_0000002518251606.png)

9. After the migration is complete, stop the ping test and check whether the number of lost packets is less than 20.

    ![Statistics output after the ping test is stopped, showing the number of sent, received, and lost packets](figures/en-us_image_0000002549891371.png)

**Important Notes<a name="section848012533393"></a>**

- During migration testing, the VM drive image may occasionally become corrupted. After successful migration, error messages similar to the following may appear when you use the VM.

    ![System error message output in the VM when the VM drive image is corrupted](figures/en-us_image_0000002518411514.png)

    To resolve this issue, perform the following steps:

    1. Restart the VM into emergency mode.
    2. Run the `fsck -y /dev/mapper/openeuler-root` command in emergency mode for repair.
    3. Restart the VM after the repair.

- After the migration, the VM shows the CPU frequency of the source physical machine, which may not match the target machine frequency. Single-core performance testing confirms that this is purely a display issue with no actual impact on the VM CPU performance.

    ![Screenshot of viewing the CPU frequency in the VM, showing a frequency consistent with the source physical machine](figures/en-us_image_0000002549771355.png)

- During QEMU compilation, the following undefined variable error may occur.

    ![Error message output for an undefined variable during QEMU compilation](figures/en-us_image_0000002518251604.png)

    To resolve this issue, perform the following steps:

    1. Edit the file where the error occurs.

        ```bash
        vim ../crypto/hash-gcrypt.c
        ```

    2. Add a definition for the variable `i` on the line that causes the error, then save the file and exit.

        ```bash
        for (int i = 0;i < niov; i++)
        ```

    3. Compile QEMU again.
 
## Change History

|Version|Date|Description|
|-------|-------|-------|
|01|2025-06-30|This is the first official release.|
