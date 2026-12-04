# Local Area Network

A local area network (LAN) is a computer network that connects devices within a limited geographic area, such as a single building, office, school, or home. LANs allow computers, printers, servers, and other devices to share resources and communicate with one another at high data rates. They form the foundation of most institutional and residential networking and serve as the building blocks for larger internetworks.

## Characteristics

A LAN is defined primarily by its scope. Distances are typically measured in meters to a few kilometers, distinguishing it from a wide area network (WAN), which spans cities, countries, or continents, and a metropolitan area network (MAN), which covers a city or campus. Because the connected devices are close together, a LAN can use inexpensive, high-bandwidth transmission media that would be impractical over long distances.

LANs generally operate under a single administrative authority, such as an organization's information technology department or a household. This central control simplifies configuration, security, and troubleshooting. Data rates commonly range from 100 megabits per second to 10 gigabits per second or more, with latency far lower than that of WAN links.

## Topologies

Network topology describes how devices are arranged and interconnected. Common LAN topologies include:

- **Bus**: All devices share a single backbone cable. Simple but prone to collisions and difficult to troubleshoot.
- **Star**: Every device connects to a central hub or switch. This is the dominant topology in modern wired LANs because it isolates faults and simplifies management.
- **Ring**: Devices form a closed loop, with data passing from one node to the next. Rare in modern deployments.
- **Mesh**: Devices interconnect redundantly, offering high resilience at greater cost and complexity.

Logical topologies may differ from physical ones; a network wired as a star can behave logically as a bus or ring depending on the protocols used.

## Transmission Media

LANs use either wired or wireless media. Wired LANs typically employ twisted-pair copper cabling, such as Category 5e or Category 6, terminated with modular connectors. Fiber-optic cable is used where higher bandwidth, longer runs, or immunity to electromagnetic interference is required.

Wireless LANs (WLANs) transmit data over radio waves, usually following the IEEE 802.11 family of standards, commonly known as Wi-Fi. Wireless access points bridge wireless clients to the wired infrastructure. Wireless LANs offer mobility and reduced cabling but can suffer from interference, variable signal strength, and security challenges.

## Protocols and Standards

The most influential LAN standards come from the IEEE 802 project. Ethernet (IEEE 802.3) dominates wired LANs, while Wi-Fi (IEEE 802.11) dominates wireless ones. These standards define the physical signaling and the data link layer, including addressing and access methods.

Above the data link layer, LANs commonly use the Internet Protocol (IP) for addressing and routing, with Transmission Control Protocol (TCP) or User Datagram Protocol (UDP) for transport. Higher-level protocols and services, such as Domain Name System (DNS), Dynamic Host Configuration Protocol (DHCP), and file-sharing protocols, operate over this stack.

## Devices

Typical LAN hardware includes network interface controllers (NICs) in each device, switches that forward frames within the network, routers that connect the LAN to other networks, and access points for wireless connectivity. Hubs, once common, have largely been replaced by switches because switches reduce collisions by sending traffic only to the intended port.

## Uses and Evolution

LANs enable resource sharing, centralized data storage, email, printing, and collaborative applications. They underpin enterprise computing, educational institutions, and home networks. Virtual local area networks (VLANs) allow a single physical infrastructure to be partitioned into logically separate networks, improving security and traffic management.

Over time, LAN speeds have increased from a few megabits per second to multi-gigabit rates, and wireless has moved from a convenience to a primary access method. Software-defined networking and cloud-managed equipment are increasingly common, allowing centralized control over many distributed LANs. Despite these changes, the core purpose of the LAN remains unchanged: fast, reliable, locally managed communication among nearby devices.
