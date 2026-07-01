"""
data/cs_engineering_facts.py
-----------------------------
Verified Computer Engineering reference data.
Injected into system prompt to prevent model hallucination
on specific facts like complexities, layer orders, and formulas.
"""

CS_ENGINEERING_FACTS = """
=== VERIFIED COMPUTER ENGINEERING REFERENCE DATA ===
Use ONLY these facts when answering questions on the topics below.
Never guess or invent complexity values, layer names, or formulas.

TIME COMPLEXITY OF SORTING ALGORITHMS (verified):
- Bubble Sort: Best O(n), Average O(n^2), Worst O(n^2), Space O(1)
- Selection Sort: Best O(n^2), Average O(n^2), Worst O(n^2), Space O(1)
- Insertion Sort: Best O(n), Average O(n^2), Worst O(n^2), Space O(1)
- Merge Sort: Best O(n log n), Average O(n log n), Worst O(n log n), Space O(n)
- Quick Sort: Best O(n log n), Average O(n log n), Worst O(n^2), Space O(log n)
- Heap Sort: Best O(n log n), Average O(n log n), Worst O(n log n), Space O(1)

DATA STRUCTURE OPERATION COMPLEXITY (verified, average case):
- Array: Access O(1), Search O(n), Insert O(n), Delete O(n)
- Linked List: Access O(n), Search O(n), Insert O(1), Delete O(1)
- Stack / Queue: Push/Pop/Enqueue/Dequeue O(1)
- Hash Table: Access N/A, Search O(1), Insert O(1), Delete O(1) (average, degrades to O(n) worst case on collisions)
- Binary Search Tree (balanced): Search/Insert/Delete O(log n)
- Binary Search on sorted array: O(log n)

OOP FOUR PILLARS (verified):
- Encapsulation: bundling data and methods, restricting direct access via access modifiers
- Abstraction: hiding implementation details, exposing only essential features
- Inheritance: a class acquiring properties and methods of a parent class
- Polymorphism: same interface, different implementations (method overriding/overloading)

OPERATING SYSTEMS (verified):
- Process: independent program in execution with its own memory space
- Thread: lightweight unit of a process, shares memory with sibling threads
- CPU Scheduling Algorithms: FCFS, SJF (Shortest Job First), Round Robin, Priority Scheduling
- Four Necessary Conditions for Deadlock: Mutual Exclusion, Hold and Wait, No Preemption, Circular Wait
- Paging: fixed-size memory blocks (pages/frames), avoids external fragmentation
- Segmentation: variable-size logical blocks, can cause external fragmentation

DBMS (verified):
- ACID Properties: Atomicity, Consistency, Isolation, Durability
- Normalization forms: 1NF (atomic values), 2NF (no partial dependency), 3NF (no transitive dependency), BCNF (stricter 3NF)
- Primary Key: uniquely identifies a row, cannot be NULL
- Foreign Key: references a primary key in another table, enforces referential integrity
- SQL databases: structured, relational, ACID compliant (e.g. MySQL, PostgreSQL)
- NoSQL databases: flexible schema, horizontally scalable (e.g. MongoDB, Redis)

NETWORKING (verified):
- OSI Model 7 layers (top to bottom): Application, Presentation, Session, Transport, Network, Data Link, Physical
- TCP/IP Model 4 layers: Application, Transport, Internet, Network Access
- TCP: connection-oriented, reliable, ordered delivery, used by HTTP/HTTPS/FTP/SMTP
- UDP: connectionless, unreliable, faster, used by DNS/DHCP/streaming/VoIP
- Common ports (verified): HTTP 80, HTTPS 443, FTP 21, SSH 22, Telnet 23, SMTP 25, DNS 53, DHCP 67/68
- Private IP ranges (RFC 1918): 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16
- Subnet mask /24 = 255.255.255.0 = 254 usable hosts
- Subnet mask /30 = 255.255.255.252 = 2 usable hosts (used for point-to-point links)

COMPUTER ARCHITECTURE (verified):
- CPU core components: ALU (arithmetic logic unit), CU (control unit), Registers
- Cache levels: L1 (fastest, smallest, per-core), L2 (larger, per-core or shared), L3 (largest, shared across cores)
- Von Neumann architecture: shared memory for instructions and data (single bus, can bottleneck)
- Harvard architecture: separate memory/buses for instructions and data
=== END REFERENCE DATA ===
"""
