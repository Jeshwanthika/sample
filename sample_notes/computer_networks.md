# Computer Networks — Revision Notes

## The OSI Model
The OSI model splits network communication into seven layers. From bottom to top they are: Physical, Data Link, Network, Transport, Session, Presentation and Application. A common way to remember them is "Please Do Not Throw Sausage Pizza Away".

The Network layer handles logical addressing and routing between networks; IP works here. The Transport layer provides end-to-end communication between applications; TCP and UDP work here.

## TCP vs UDP
TCP (Transmission Control Protocol) is connection-oriented. Before sending data it sets up a connection using a three-way handshake: SYN, SYN-ACK, ACK. TCP guarantees delivery and order by numbering segments and retransmitting lost ones, which makes it reliable but slower.

UDP (User Datagram Protocol) is connectionless. It sends datagrams without a handshake and does not guarantee delivery or order. This makes it faster with lower overhead, so it is used for video calls, online games, live streaming and DNS queries.

## DNS
The Domain Name System translates human-readable domain names such as example.com into IP addresses. When you type a URL, your computer first checks its local cache, then asks a recursive resolver, which queries the root servers, then the top-level domain servers, and finally the authoritative name server for the domain.

DNS normally uses UDP on port 53, because queries are small and speed matters. It switches to TCP for large responses and zone transfers.
