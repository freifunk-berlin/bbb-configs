# Developer Guide

This guide explains the directory structure of the project and variables within the config files.

## locations/

`locations/` holds all the location specific configuration. To create a new location add a new file named  `$LOCATIONNAME.yml`. The name should only contain `a-z`, `0-9` and `-`.

As this format is new there are still some old locationdata you can find at `groups_vars/` and `host_vars/`. These old configurations work the same way except being spilt into different files. For new locations only use `locations/`.

There are default values defined in `group_vars/all/`. You can override the variables by redefining them in the `$LOCATIONNAME.yml`.

The following chapters describes the individual parts of the configuration file.

### location name

This name has to be consistent with the filename and the prefix for individual devices.

```yml
---

location: magda # a string with the name of the location
```
### general infos

This part defines general values that are used e.g. in [Hopglass](https://hopglass.berlin.freifunk.net) and [OpenWifiMap](https://openwifimap.net).

```yml
location_nice: roof top, Street 42, 10573 Berlin  # any string that describes your location. It should contain an address.
latitude: 52.484948320
longitude: 13.443380903
altitude: 42                                      # in meter above sea level
height: 13                                        # in meter above ground level
```

### contact details

Please mind that a contact is mandatory. If you don't like to give your email address, you can use the link to the contact form, that you've got from [config.berlin.freifunk.net](https://config.berlin.freifunk.net). Locations maintained by the entire community can use `community: berlin` instead. This will set default community values.

```yml
contact_name: 'Petrosilius Quaccus'
contact_nickname: 'Petro'
# contacts must be a list. Even if only one contact is given
contacts:
  - 'quaccus@example.com'
  - 'https://config.berlin.freifunk.net/contact/446x/ImZmZnctZV0LTA0Ig.FFbQ8w._ZCA4hFY3zR8MdDVNrv3okqwPU'
```
### hosts

This section describes every OpenWrt-device.

```yml
hosts:
  - hostname: magda-core               # the name of the device. The location-part of the name must match `location:` defined above
    role: corerouter                   # devices role. Could either be 'corerouter', 'ap' or 'gateway'
    model: "avm_fritzbox-7530"         # model name like written in the corresponding file name in group_vars/
    wireless_profile: freifunk_default # activates wifi with freifunk-default-settings on this device. By default only APs have activated wifi.
```
#### PoE

Some devices use POE-Ports. To enable them, just give the parameter `poe_on` and the port. For example:

```yml
    poe_on: [0]
```

Multiple ports can be specified as a list:

```yml
    poe_on: [0,1,2,3]
```

#### MAC Addresses

A few devices also require an override to properly set the MAC address. The command to read the address from the device should be documented in the corresponding model file.

Without the `mac_override` these devices will still function, but generate a new MAC address on each boot. This causes the devices to appear multiple times in the devices listing of switches and also changes the link local address of the device as it is based on the MAC address.

```yml
    mac_override: {eth0: XX:XX:XX:XX:XX:XX}
```

#### Init Script rc.local

For special use cases you can add lines to `/etc/rc.local`. It runs at the end of every boot, not only after the installation, so the lines have to work when they run again, e.g. `uci set` followed by `uci commit` and a reload. One use case is untagging certain vlans on some ports. For this it is important to check the model file at `group_vars/` to find the correct ports.

```yml
    host__rclocal__to_merge:
      - |
        # Untag mesh traffic for a Airfiber as they cant do it themself
        uci set network.vlan_10.ports='lan1:t lan2:u lan3:t lan4:t lan5:t'
        # Untag DHCP on ports 4 and 5 for convenient maintenance'
        uci set network.vlan_40.ports='lan1:t lan2:t lan3:t lan4:u lan5:u'
        uci commit network; reload_config
```

#### Flow Offloading

You can enable flow offloading to drastictly improve performance for mediatek chipsets starting from SoC mt7621. More Infos are available in the [OpenWrt Wiki](https://openwrt.org/docs/guide-user/perf_and_log/flow_offloading).

```yml
    # Possible values: none, sw, hw
    flow_offload: hw
```

**WARNING:** Due to [kernel limitations](https://www.kernel.org/doc/html/v5.15/networking/nf_flowtable.html#limitations) you might encounter problems with wifi roaming or when changing wifi bands. [Hardware offload](https://openwrt.org/docs/guide-user/perf_and_log/flow_offloading) bypasses QoS traffic controls (like [bandwith-limits](#bandwith-limits)) at high priority making former ineffective.

### monitoring

All OpenWrt-devices have monitoring enabled. To activate monitoring for other devices we use SNMP. The core router will collect and report statistics for the devices. Make sure SNMP is activated on the proprietary device with the community set to public. You can find an overview with all available profiles at `group_vars/all/snmp_profiles.yml`

```yml
snmp_devices:
  - hostname: segen-f2a   # hostname
    address: 10.31.6.11   # static ip of the device
    snmp_profile: airos_8 # SNMP profile
```

### remote logging

The log of a router is kept in memory and lost with every reboot. To also send it to a syslog server, set its address for the location or for single hosts:

```yml
log_ip: 10.31.42.10
log_port: 514   # optional, default
log_proto: udp  # optional, udp (default) or tcp
```

The server gets the lines in the BSD syslog format (RFC 3164) with the hostname of the router.

A router with a USB port can also write its log to a USB stick, where it survives reboots and new images:

```yml
log_usb: true
log_usb_size: 10240         # optional, size of the log file in KiB (default)
log_usb_device: /dev/sdb1   # optional, default is the first USB storage device (/dev/sda1 or /dev/sda)
```

The log is written to `<hostname>.log` on the stick, a full file is kept once as `<hostname>.log.old`. The stick can be formatted with FAT32, exFAT or ext4. The logging starts when the stick gets mounted, also when it is plugged in later. Lines logged before that are not written.

### airos dfs reset

This section holds information about airos devices and how to access them. The information is used to initiate a DFS reset within a specific time window after a DFS event was detected.

```yml
airos_dfs_reset:
  - name: "segen-f2a"          # name of the device
    target: "10.31.6.11"       # static ip of the device
    username: "ubnt"           # root username
    password: "file:/root/pwd" # location to a password file within the core-router
    daytime_limit: "2-7"       # time window for DFS reset
```

### network

This part defines IP-Addresses, WIFI-Properties, Mesh and so on.

```yml
# ROUTER: 10.31.42.0/26       # add a overview of all reserved addresses at the top as a comment
# --MGMT: 10.31.42.0/28
# --MESH: 10.31.42.16/28
# --DHCP: 10.31.42.32/27

ipv6_prefix: "2001:bf7:860::/56"

networks:
  - vid: 10                   # vlan-id
    role: mesh                # what this vlan does (mesh, dhcp, mgmt)
    name: mesh_sama           # the name has a 12 characters limit. It should only contain lower letters and underscores
    ptp: true                 # changing the mode from mesh to ether for reducing the airtraffic for
                              # point to point connections by ignoring the hidden node problem
    prefix: 10.31.42.16/32    # single ipv4-address for meshing
    ipv6_subprefix: -10       # take an address from the back of the IPv6-block. Best practice is
                              # to use the same value as the vlan-id for everything except dhcp and
                              # mgmt to avoid duplicate addresses.
    mesh_metric_lqm: ['default 0.8'] # link quality multiplier is used to artificially make routes
                              # worse for olsr, so certain links are preferred. Must be higher then 0.2,
                              # otherwise link wont work. Only used to connect to Falter-Routers.
    mesh_metric: 1024         # overrides the default metrics for for babel routing.
                              # Lower metrics means a route is preferred. Babel is used within BBB-Configs.
                              # Defaults can be found at group_vars/all/general.yml
    untagged: true            # untags the vlan. It is commonly used for tunnel-uplinks. Only one
                              # network can be untagged. For more advanced use cases, look under
                              # hosts section at rc.local

  - vid: 20
    role: mesh
    name: 11s_n_5g
    prefix: 10.31.42.17/32
    ipv6_subprefix: -20
    mesh_ap: magda-core       # name of the ap that should mesh via 802.11s. Must be the same as in the hosts section above
    mesh_radio: 11a_standard  # name of the wireless band. Can be 11a_standard for 5 GHz and 11g_standard for 2.4 GHz
    mesh_iface: mesh

  - vid: 40
    role: dhcp                # dhcp server will run on core-router and serve it's network on vid 40
    prefix: 10.31.42.32/27
    ipv6_subprefix: 0
    inbound_filtering: true   # blocks traffic from outside to the dhcp clients. This helps with client security
    enforce_client_isolation: true # blocks traffic between clients within this vlan. This helps with client security
    no_corerouter_dns_record: true # Add this option to every dhcp-network that is not the main one, for example a private dhcp-network
    assignments:              # assign static addresses to devices
      magda-core: 1

  - vid: 41
    role: dhcp
    name: priv
    prefix: 192.168.0.0/24    # with nat: true, IPv4 may be RFC1918 and is reused freely across locations
    ipv6_subprefix: 1         # IPv6 stays native Freifunk; combine with inbound_filtering for privacy
    inbound_filtering: true
    nat: true                 # masquerade IPv4 behind the core-router's Freifunk address. The prefix is not
                              # announced via Babel/OLSR, and hosts get <name>.lan DNS records on the core only
    dhcp_start: 11            # first address of the DHCP pool (default 2). Keeps lower addresses free for static hosts
    no_corerouter_dns_record: true
    assignments:
      magda-core: 1
      magda-nas: 8

  - vid: 42
    role: mgmt                # create a management vlan in which we can reach every device on this site for maintenance
    prefix: 10.31.42.0/28
    gateway: 1
    dns: 1                    # used to tell accesspoints the location of dns server at assignment number n
    ntp: 1                    # used to tell accesspoints to use the ntp server of the core router
    ipv6_subprefix: 2
    assignments:              # assign static(!) addresses from mgmt-network to individual devices/interfaces.
      magda-core: 1           # core router gets 1st address. In result it will be reachable at 10.31.42.1
      magda-switch: 2         # 10.31.42.2 ...
      magda-sama: 3           # interface for mesh link to sama def'd at vid-10 (see above) gets 3rd address (for mgmt only)
      magda-ost-5ghz: 4
      magda-ap1: 5
      magda-ap2: 6
      magda-ap3: 7
      magda-ap4: 8            # 10.31.42.8

location__channel_assignments_11a_standard__to_merge:
  # AP-id, wifi-channel, bandwidth, txpower. Can be empty for default values
  magda-ap1: 36-20-15
  magda-ap2: 40-20-15
  magda-ap3: 44-20-15
```

The VLAN ID (vid) usually follow this numbering convention. They should be sorted in ascending order in the file.

```yml
10+ for airmax & co mesh links
20+ for 11s mesh
40+ DHCP Clients
42  MGMT
50  Wireguardtunnel
```

### uplink via tunnel

A local uplink over a "normal" internet connection can be added. All the traffic will be routed through a Wireguard-VPN-Tunnel. The lo
If for some reason you are in need of an uplink via a "normal" internet connection, a wireguard
tunnel can be an easy and safe solution. In that case you can add one or more tunnel networks:

```yml
  - vid: 50
    role: uplink

  - role: tunnel
    ifname: ts_wg0
    mtu: 1280
    prefix: 10.31.142.120/32
    wireguard_port: 51820

  - role: tunnel              # only one tunnel is required. Running two makes the failover faster when one breaks
    ifname: ts_wg1
    mtu: 1280
    prefix: 10.31.142.121/32
    wireguard_port: 51821
```

If there are routes via the tunnels the following command will show a non empty result, when run on the node
`(echo /routes | nc 127.0.0.1 9090) | grep '"networkInterface": "ts_'`. For uplinks that should only act as backup connection you should adjust the link metrics. See the network section for a example of Babel Metric and OLSR LQM.

If you have multiple uplinks and want one to be preferred, set different link metrics for the different uplinks.

### uplink via wireless

You can configure the router to connect to an existing external WiFi network (e.g., a neighbor's home internet) and use it as an uplink. The wireless interface operates in station mode and is placed inside the tunspace namespace alongside the wireguard tunnel.

```yaml
  - vid: 51
    role: wireless_uplink
    wireless_ssid: "NeighborWiFi"
    wireless_encryption: psk2             # none, psk2, sae, sae-mixed
    wireless_key: "file:/root/wireless_uplink_key"  # Required if wireless_encryption is not none
    wireless_hidden: true                 # Optional: connect to hidden SSID
    radio: 11g_standard                   # 11g_standard or 11a_standard
    uplink_ipv4: 192.168.1.42/24          # Optional: DHCP if omitted
    uplink_gateway: 192.168.1.1           # Required if uplink_ipv4 is set

  - role: tunnel
    ifname: ts_wg0
    ...
```

The wireless uplink works together with tunnel configurations. The wireless interface is moved into the tunspace namespace where the wireguard tunnel also operates.

**Encryption modes:**
- `none` - Open network (no password)
- `psk2` - WPA2-PSK
- `sae` - WPA3 SAE
- `sae-mixed` - WPA2/WPA3 mixed mode

**Notes:**
- Only usable on corerouter role
- The specified radio must be available on the router model
- Passwords use the `file:/path/to/file` pattern and are replaced on first boot
- **Mesh networks on the same radio will not be configured.** On the core router, when a wireless uplink is configured on a radio, any mesh (802.11s) interfaces on that same radio will be skipped. This is because both the STA (wireless uplink) and the mesh interfaces would try to set the channel. Whoever succeeds first defines it, making the configuration unreliable.

**Device Limitations:**
Not all devices support running multiple APs, 802.11s mesh, and a STA (station) interface simultaneously on the same radio. To check if your device supports this configuration, run:

```
iw phy phy0 info
```

Look for the "valid interface combinations" section. Each line describes which combinations of interface types the radio can handle concurrently. For example:

```
valid interface combinations:
         * #{ IBSS } <= 1, #{ AP, mesh point } <= 16, #{ managed } <= 19,
           total <= 19, #channels <= 1, STA/AP BI must match, radar detect widths: { 20 MHz (no HT), 20 MHz, 40 MHz, 80 MHz, 160 MHz }
```

If your device doesn't support the combination you need, consider:
- Using a separate radio for the wireless uplink (e.g., 2.4 GHz radio for uplink, 5 GHz for mesh/AP)
- Using a different device model that supports the required combination

**Channel Limitations:**
When using a wireless uplink, the radio will use whatever channel is configured on the upstream network and may not be able to mesh with other routers. Our mesh network typically uses channel 13 (2.4 GHz) or channel 36 (5 GHz).

Since most devices are equipped with two radios, you can use one radio for the uplink and the other for meshing with a neighbor. However, depending on the frequency band remaining for meshing, you may get lower bandwidth (2.4 GHz) or reduced range (5 GHz).

### uplink over LTE modem

Many LTE USB sticks work as a so called USB CDC Net device. They emulate a standard ethernet device without any need for further configuration.

```yml
  - vid: 50
    untagged: true
    ifname: eth1              # Add here the emulated interfacename
    role: uplink

  - role: tunnel
    ifname: ts_wg0
    mtu: 1280
    prefix: 10.31.142.120/32
    wireguard_port: 51820
```

Some integrated LTE modems work with the [QMI protocol](https://openwrt.org/docs/guide-user/network/wan/wwan/ltedongle) instead, which requires basic configuration of the modem.

```yml
  - vid: 50
    untagged: true
    ifname: wwan0
    role: uplink
    uplink_mode: direct

  - role: tunnel
    ifname: ts_wg0
    mtu: 1280
    prefix: 10.31.142.120/32
    wireguard_port: 51820

qmi:
  - name: wwan
    device: /dev/cdc-wdm0
    apn: internet
    pdptype: ipv4
```

### uplink over PPPoE/VDSL

A corerouter can dial PPPoE on a line it owns, e.g. the built-in VDSL modem of a FRITZ!Box. With `uplink_mode: root` tunspace doesn't create a namespace and runs the tunnel over the default route of the PPPoE session. Don't use it for borrowed uplinks like a neighbor's wifi. IPv6 is requested with DHCPv6-PD on the `<name>6` interface.

```yml
dsl:                          # only for the built-in VDSL modem
  annex: j
  tone: b
  xfer_mode: ptm              # optional, with line_mode the modem only tries VDSL
  line_mode: vdsl             # optional

networks:
  - role: uplink
    name: wan
    ifname: dsl0
    vid: 7                    # VLAN of the provider, e.g. 7 for Deutsche Telekom resellers
    uplink_mode: root
    uplink_proto: pppoe
    pppoe_username: "file:/root/pppoe_user"
    pppoe_password: "file:/root/pppoe_pass"
    ipv6_reqaddress: try      # optional, odhcp6c reqaddress
    ipv6_norelease: true      # optional, keep the prefix across reconnects
    ipv6_default_route: true  # optional, needed for direct_internet networks

  - role: tunnel
    ifname: ts_wg0
    mtu: 1280
    prefix: 10.31.142.120/32
    wireguard_port: 51820
```

The uplink gets a `wan` firewall zone which rejects incoming connections. Its default route lives in the main table, so all Freifunk networks and the tunnel move into the VRF `vrf_freifunk`, where Babel installs its routes. dnsmasq, dropbear, uhttpd, collectd and the BGP sessions of bgpdisco run in the VRF, other services on the router can't reach the mesh. The VRF table is looked up before the local table, so hosts in the Freifunk networks can't reach the addresses the router has outside of the VRF. Processes in the VRF can't reach the resolver on the loopback interface, so `/etc/resolv.conf` also lists the address of the router in the VRF.

It needs `bird_only: true`, `kmod-vrf` (added automatically), a tunspace version which supports the `root` topology, and procd, dnsmasq, dropbear, uhttpd and collectd with support for the procd `vrf` instance parameter.

#### uplink watchdog

A router with a PPPoE uplink is only reachable through that uplink, so it tries to recover it on its own. If it can't ping the internet through the uplink, it restarts the interface after 5 minutes, the DSL modem after 15 minutes and itself after one hour, each repeatedly until the uplink is back. After a boot the reboot step only starts counting once the router has been up for an hour, so during an outage of the provider the router reboots about every two hours. The steps ping through the default route of the uplink and don't set the watchcat `interface` option: watchcat would then restart all steps on every event of the interface, also on its own restart of it, and the later steps would never run.

```yml
uplink_watchdog: true                    # default
uplink_watchdog_hosts: [9.9.9.9, 1.1.1.1]
uplink_watchdog_restart_interface: 5m    # 0 skips a step
uplink_watchdog_restart_dsl: 15m
uplink_watchdog_reboot: 1h
```

#### direct internet access

With a PPPoE uplink, a `dhcp` network can use the line directly instead of Freifunk, e.g. for a private wifi:

```yml
  - vid: 41
    role: dhcp
    name: private
    prefix: 10.31.203.64/27
    inbound_filtering: true
    no_corerouter_dns_record: true
    direct_internet: true
    ip6class: [wan6, local]   # IPv6 /64 from the prefix delegated to wan6 and from ula_prefix
    assignments:
      otto-core: 1
```

The network stays in the main table with the uplink, so it has no routes to Freifunk and Freifunk has none to it. It is masqueraded to the `wan` zone, not announced to the mesh and served by its own dnsmasq and dropbear instances.

The prefix delegated to the uplink can change with every dial-in. Set a ULA prefix to give the hosts of the network addresses which stay the same, e.g. for Matter and HomeKit devices:

```yml
ula_prefix: "fd12:3456:789a::/48"   # use a random one
```


### ext

The `ext` role is used to integrate external networks with the Freifunk router. This is useful in several scenarios:

**Extend external network via ports**: When you have an external network (e.g., a FritzBox with 192.168.x.x IP range) and want to extend it through the Freifunk router's ports:

```yml
  - vid: 41
    role: ext
    name: private
    untagged: true
```

**Redistribute via WiFi**: To expose an external network via its own SSID with a custom wireless profile:

```yml
  - vid: 41
    role: ext
    name: private
    no_corerouter_dns_record: true
    enforce_client_isolation: false
```

Along with a wireless profile that references the network by name:

```yml
location__wireless_profiles__to_merge:
  - name: hts4
    devices:
      - radio: 11g_standard
      - radio: 11a_standard
    ifaces:
      - mode: ap
        ssid: hts4
        encryption: sae-mixed
        key: "file:/root/wifi_pass"
        network: private
        radio: [11a_standard, 11g_standard]
        ifname_hint: pr
```

See [wireless profiles](#wireless-profiles) for more details.

**Container networking**: To make Podman/Docker container networks routable in the mesh:

```yml
  - vid: 43
    untagged: true
    ifname: podman0
    name: podman
    role: ext
    prefix: 10.248.33.72/29
    ipv6_subprefix: 3
    assignments:
      podtwo-core: 1
```

### bandwith limits

An optional configuration parameter can be added to any non-tunnel interface to limit the bandwitdh available on that interface.  When either `ingress` or `egress` are included in any interface definition, qos-scripts will be installed.  The values for `ingress` and `egress` are in MBit/s.

```yml
  - vid: 50
    rold: uplink
    ingress: 150     # limit downloads to 150MBit/s
    egress: 50       # limit uploads to 50MBit/s
```

**WARNING:** This is made ineffective if [flow offloading](#flow-offloading) is enabled.

By default this installs [`qos-scripts`](https://github.com/openwrt/packages/tree/master/net/qos-scripts) (a legacy HTB-based shaper). To use [`qosify`](https://github.com/openwrt/qosify) instead - a maintained CAKE + eBPF-based shaper with DSCP classification and per-link overhead compensation, recommended for new links - add `qos_engine: qosify`:

```yml
  - vid: 50
    role: uplink
    ingress: 150
    egress: 50
    qos_engine: qosify
    qosify_overhead_type: pppoe-llcsnap   # optional, defaults to 'none' - see qosify's overhead_type
    qosify_overhead_vlan: 1               # optional, VLAN tags on the line, e.g. for VDSL with VLAN 7
```

UDP traffic without a rule is set to best effort. To keep the DSCP values the devices set and only mark unmarked UDP traffic as best effort, set this for the location or host:

```yml
qosify_dscp_default_udp: "+besteffort"
```

Additional rules, in the syntax of qosify's mapping files, override the defaults of `/etc/qosify/00-defaults.conf`, for example to mark SSH as best effort unless the client sets a DSCP value:

```yml
qosify_rules:
  - "tcp:22 +besteffort"
```

### ad blocking

Corerouters can block ads with dnsmasq:

```yml
adblock_enabled: true
adblock_provider: lean   # fast (default) or lean
```

`fast` uses adblock-fast from the OpenWrt packages feed, `lean` uses adblock-lean from the falter feed. adblock-lean is configured with the `adblock_lean_*` variables in `group_vars/role_corerouter/general.yml`. It blocks ads and threats with the hagezi `pro` and `tif.mini` lists, the `medium` preset of adblock-lean. The blocklist is kept in memory, so the router downloads it again after a reboot.

By default it filters the `default` dnsmasq instance. On a router with direct internet networks that instance only serves them, the Freifunk networks are served by the instance in the VRF, which can be filtered as well:

```yml
adblock_lean_dnsmasq_instances:
  - default
  - vrf_freifunk
```

On a router with a VRF, run adblock-lean from the private network or the console. From an SSH session over the Freifunk network it can't reach the `default` instance, so its checks fail. The instance in the VRF is tested with `ip vrf exec`.

### images with custom packages

To build images with patched or additional packages, build your own ImageBuilder from an OpenWrt tree:

```sh
./build-imagebuilder.sh ~/openwrt example-core
```

The script collects the packages of the given hosts, selects them in the OpenWrt tree and builds an ImageBuilder which contains all of them and uses no remote repositories. The tree needs all feeds the packages come from, including `falter`. Packages are taken from the tree and its feeds as they are, so patch them there or point a feed to a local checkout with `src-link` in `feeds.conf`. A single package of a feed can be replaced with `-o <package-dir>`.

The script replaces the `.config` of the tree and keeps a backup next to it. Then set the ImageBuilder for the hosts and build the images as usual:

```yml
hosts:
  - hostname: example-core
    openwrt_version: snapshot   # has to match the OpenWrt tree
    imagebuilder: "/home/user/openwrt/bin/targets/ipq40xx/generic/openwrt-imagebuilder-ipq40xx-generic.Linux-x86_64.tar.zst"
    imagebuilder_standalone: true
```

### ssh-keys

By default the ssh-keys within `all/ssh-keys.yml` will be installed on all hosts. To add additional ssh keys use this format:

```yml
location__ssh_keys__to_merge:
  - comment: John
    key: ssh-ed25519 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX Keyname
```

If you do not want the ssh-keys within `all/ssh-keys.yml` installed, you can use this way to override the default keys:

```yml
ssh_keys:
  - comment: John
    key: ssh-ed25519 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX Keyname
```
### packages

To add packages to a specific host, add the packages to the host definition:

```yml
hosts:
  - hostname: example-core
    role: corerouter
    model: "cudy_tr3000-v1"
    host__packages__to_merge:
      - htop
      - nano
      - curl
```

To remove a package that is installed by default, prefix it with a `-`:

```yml
host__packages__to_merge:
  - "-kmod-ath10k-ct -ath10k-firmware-qca988x-ct"
  - "kmod-ath10k ath10k-firmware-qca988x"
```

This is useful for replacing kernel modules with alternative versions.

### sysfs overrides and CPU governor

`sysfs_overrides` writes arbitrary `value`s to arbitrary sysfs `path`s at boot, generically - it has no knowledge of what any given path does:

```yml
sysfs_overrides:
  - path: /sys/class/leds/some-led/brightness
    value: 0
```

Applied by a dedicated `/etc/init.d/sysfs-overrides` (not `rc.local` - see below), early in boot (`START=12`), **in the order listed**. A missing path or a failed write is logged via `logger` (visible in `logread`, tag `sysfs-overrides`) and that entry is skipped; it does not abort the rest of the list or fail the boot.

Ordering matters for anything whose path only exists conditionally - the canonical example is a cpufreq governor's own tunables (e.g. `ondemand`'s `sampling_rate`, `sampling_down_factor`, `up_threshold` under `/sys/devices/system/cpu/cpufreq/ondemand/`), which the kernel only creates once that governor is actually selected. For exactly this case, use `cpu_governor` instead of a raw `scaling_governor` sysfs_overrides entry:

```yml
cpu_governor: ondemand
sysfs_overrides:
  - path: /sys/devices/system/cpu/cpufreq/ondemand/sampling_rate
    value: 400000
  - path: /sys/devices/system/cpu/cpufreq/ondemand/sampling_down_factor
    value: 5
  - path: /sys/devices/system/cpu/cpufreq/ondemand/up_threshold
    value: 40
```

`cpu_governor` is applied before `sysfs_overrides`, in the same init script, which is what guarantees the tunables directory exists by the time the entries above run - not any governor-specific logic in `sysfs_overrides` itself. `cpu_governor` only writes `cpu0`'s `scaling_governor`; this assumes a single shared cpufreq policy across all cores, true for most embedded router SoCs (verified for `avm_fritzbox-7530`/IPQ40xx via `cpu0/cpufreq/related_cpus` listing every core). Hardware with independent per-core policies needs one `sysfs_overrides` entry per core instead of `cpu_governor`.

### wireless profiles

<!-- TODO: this section needs to be improved -->

An individual wireless profile can be added to your location. A common use case is a private SSID.

```yml
location__wireless_profiles__to_merge:

  - name: foobar
    devices:
      - radio: 11g_standard
      - radio: 11a_mesh
      - radio: 11a_standard
        disabled: false # Enable radio (default)
        legacy_rates: false # Disable lower bandwidth rates (default)
        country: 'DE' # Set German country code for radio compliance (default)
        channels: [36, 100] # Channels to use after a radar, see below (default: any)

    ifaces:
      - mode: ap
        ssid: berlin.freifunk.net
        encryption: none
        network: dhcp
        radio: [11a_standard, 11g_standard]
        ifname_hint: ff

      - mode: ap
        ssid: berlin.freifunk.net Encrypted
        encryption: owe
        network: dhcp
        radio: [11a_standard, 11g_standard]
        ifname_hint: ffowe
        ieee80211w: 1

      - mode: ap
        ssid: Private Wifi
        encryption: psk2
        key: 'file:/root/wifi_pass'  # the location of the file containing the wifi password
        network: prdhcp
        radio: [11a_standard, 11g_standard]
        ifname_hint: prdhcp
        ieee80211r: true # fast roaming between the radios and APs with this SSID
```

A radio without an entry in `devices` uses the defaults.

#### channels after a radar

The channels 52 to 144 are shared with weather and military radars (DFS). When a radio finds a radar on its channel, it has to leave it for at least 30 minutes (non-occupancy period, NOP). hostapd then moves to a random channel. If that is a DFS channel as well, all clients are disconnected for at least a minute, because the radio has to check it for radars first (channel availability check, CAC).

`channels` limits the choice. With `channels: [36, 100]` a radio on channel 100 moves to channel 36, which needs no check, and the clients follow without losing the connection. hostapd only looks at the first channel of each block with the width of the radio, so only these can be in the list:

| width  | channels without a check | channels with a check                  |
| ------ | ------------------------ | -------------------------------------- |
| 20 MHz | 36 to 48, 149 to 165     | 52 to 64, 100 to 144                   |
| 40 MHz | 36, 44, 149, 157         | 52, 60, 100, 108, 116, 124, 132        |
| 80 MHz | 36, 149                  | 52, 100, 116, 132                      |

At least one channel without a check is required. With 160 MHz there is none, so `channels` can't be used. In Germany only 25 mW are allowed on the channels from 149. The list is only used by access points, not by a mesh or an uplink via wireless.

#### return to the DFS channel

hostapd doesn't return to the configured channel after the NOP. To do that in the night, set for the location or for single hosts:

```yml
dfs_return: true           # default: false
dfs_return_hours: "3-4"    # optional, 03:00 to 04:59 (default)
dfs_return_max_kbits: 200  # optional, traffic of all wifi interfaces in kbit/s (default)
dfs_return_wait: 30        # optional, minutes to wait after the NOP (default)
```

The return needs a CAC, so the radio is off for about a minute (up to 10 minutes on the channels 120 to 128), and the clients have to use another radio or access point in that time. Use different hours for access points which cover the same area. `/usr/sbin/dfs-return` only restarts the radio when

- the kernel allows all channels of the block again since `dfs_return_wait` minutes
- there was little traffic for 15 minutes. A device which plays music all night delays the return.
- the last return was in another night. If the radio had to leave the channel again within a week, the wait doubles, up to 16 days.

It writes to the log what it waits for and what it did. `dfs-return -n` only shows what it would do. The state is kept in RAM, after a reboot the radio starts on the configured channel anyway.

## groups_vars/

### all/

This directory holds base configuration options that will be inserted into every router configuration. Each device will
get this options, like timezones, DNS-servers, the packagefeed-URL and so on.

There are also files for the standard ssh keys and definitions for the Wi-Fi profiles.

### model_files

These files define how BBB-Configs needs to handle different hardware models:

```yml
---
target: "ipq40xx/generic"               # target of router model
brand_nice: TP-Link                     # brand from the router in human readable form
model_nice: Archer C7                   # model from the router in human readable form
version_nice: v2                        # version from the router in human readable form, not always present

# This section is only needed for devices still using swconfig
switch_ports: 6                         # number of physical ports + one (CPU)
switch_int_port: 0                      # port-id of the CPU
switch_ignore_ports: [1, 2, 3, 4]       # omit ports, that exist in software but not in hardware (i.e. MikroTik SXTsq 5ac)
int_port: eth0                          # hardware-device on which swconfig works on

# For DSA use
dsa_ports:                              # list of ports obtained from board.json
  - lan1
  - lan2
  - wan

wireless_devices:                       # definitions for the devices radios
  - name: 11a_standard                  # 5GHz radio
    band: 5g
    htmode_prefix: VHT
    path: ffe09000.pcie/pci9000:00/9000:00:00.0/9000:01:00.0
    ifname_hint: wlan5
  - name: 11g_standard                  # 2.4GHz radio
    band: 2g
    htmode_prefix: VHT
    path: ffe0a000.pcie/pcia000:02/a000:02:00.0/a000:03:00.0
    ifname_hint: wlan2

poe_ports:                              # definitions for the devices poe Ports. You can obtain this info from /etc/board.json
  - name: PoE Power Port0
    gpio_pin: 400
    value: 0
```

Possible values for `band` are 2g for 2.4 GHz, 5g for 5 GHz, 6g for 6 GHz and 60g for 60 GHz.
Band replaces hwmode since 21.02.2.

Possible values for `htmode_prefix` are HT (802.11n), VHT (802.11ac) and HE (802.11ax).
The htmode_prefix setting corresponds with the htmode option.

To create a new model file for a device with **swconfig** you can use the following commands to get information about the switch on a standard OpenWrt install:

- `swconfig list` to list all switches e.g. switch0
- `swconfig dev switch0 help` to get information about the switch
- `swconfig dev switch0 show` to get information about the state of the switch and ports

Note: If you want to create a new model_file you can have a look at `/etc/config/wireless` on a standard OpenWrt
install to obtain the path information for the wireless_devices.

For a model using **DSA** instead of swconfig you can obtain the needed information from

`cat /etc/board.json`

### Custom OpenWrt Version

If you don't want to use the default OpenWrt version to build your location's firmware you have to create new **version file**. The version files can be found  `group_vars` directory and start with `version_` prefix e.g. `group_vars/version_25_12_snapshot.yml`

- `XX` Mayor
- `YY` Minor
- `ZZ` Bug fix / `snapshot`

Version files for specific OpenWrt versions have to follow this format: **version_XX_YY_ZZ.yml**. They also need to use the same feed version and url as their snapshot counterpart.

For stable branches there is also **version_XX_YY_latest.yml**, containing the concrete version, e.g. `openwrt_version: 25.12.6`. Models use the channel (`openwrt_version: 25.12-latest`) and the version file overrides it, so a point release bump only changes this file. Location overrides must use a concrete version, not a channel.

example filename: version_25.12.4.yml
```yml
feed_version: 1.6.0-snapshot
feed: "https://firmware.berlin.freifunk.net/feed/{{ feed_version }}/packages/__INSTR_SET__/falter/packages.adb"
uses_apk: true
```

OpenWrt switched its package manager from `opkg` to `apk` between the 24.10 and 25.12. We are currently in this transitioning phase and therefore need the options `feed` and `uses_apk`.

After creating such a file you can use

```yml
openwrt_version: XX.YY.ZZ
# for this example it would be:
openwrt_version: 25.12.4
```

in your location file to build a firmware with your specific version. It is currently **not possible** to garanty completly identical builds if too much time (>= one week) lies between to builds, do to automatic package builders. So backup your firmware builds for later uses.

## inventory/

This is an internal directory on which you don't need to care about now. If you like to learn more on it, you might read
the `README.md` file inside of it.

## roles/

This directory contains magical ansible-stuff. Unless you want to develop for this system you can safely ignore this.
