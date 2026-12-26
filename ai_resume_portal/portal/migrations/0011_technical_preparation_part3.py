import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


SUBJECTS = [
    ('dbms', 'DBMS and SQL', 'Relational data, SQL, normalization, transactions, indexes, and query design.', 1),
    ('operating-systems', 'Operating Systems', 'Processes, threads, scheduling, memory, synchronization, and file systems.', 2),
    ('computer-networks', 'Computer Networks', 'Network layers, addressing, transport, routing, DNS, and HTTP.', 3),
    ('object-oriented-programming', 'Object-Oriented Programming', 'Abstraction, encapsulation, inheritance, polymorphism, and design principles.', 4),
    ('data-structures-algorithms', 'Data Structures and Algorithms', 'Complexity analysis, core structures, algorithmic patterns, graphs, and dynamic programming.', 5),
    ('software-engineering', 'Software Engineering', 'Requirements, design, testing, version control, delivery, and maintainability.', 6),
    ('computer-architecture', 'Computer Architecture', 'Instruction execution, CPU design, memory hierarchy, and system performance.', 7),
]


TOPICS = [
    ('dbms-relational-sql', 'dbms', 'Relational Model and SQL Foundations', 'beginner',
     'Tables represent relations; rows hold records and columns hold attributes. SQL retrieves and changes data declaratively. Primary keys identify rows, while foreign keys express relationships.',
     'For an Orders table, SELECT order_id, total FROM Orders WHERE total > 100 returns only matching orders. A foreign key can connect each order to its customer.',
     'Know SELECT, WHERE, JOIN, GROUP BY, HAVING, keys, NULL behavior, and the difference between filtering rows and groups.',
     [{'question': 'What is a primary key?', 'answer': 'A column or column set that uniquely identifies each row and cannot be NULL.'}, {'question': 'When is HAVING used?', 'answer': 'HAVING filters groups after GROUP BY; WHERE filters rows before grouping.'}]),
    ('dbms-design-transactions', 'dbms', 'Normalization, Transactions, and Indexes', 'advanced',
     'Normalization reduces update anomalies by organizing facts around keys. Transactions group changes under ACID properties. Indexes speed up selected reads but cost storage and write work.',
     'A bank transfer debits one account and credits another in one transaction; both updates commit together or neither does.',
     'Review functional dependencies, 1NF/2NF/3NF, ACID, isolation anomalies, B-tree indexes, and execution plans.',
     [{'question': 'Why normalize a schema?', 'answer': 'To reduce duplicated facts and insertion, update, and deletion anomalies.'}, {'question': 'What is a trade-off of an index?', 'answer': 'It can accelerate reads but consumes storage and adds work to writes.'}]),
    ('operating-systems-processes', 'operating-systems', 'Processes, Threads, and Scheduling', 'beginner',
     'A process owns an execution context and resources; threads share much of a process address space. The scheduler allocates CPU time among runnable work.',
     'A web server may use a worker pool: workers can share cached configuration while handling independent requests.',
     'Distinguish process from thread, context switch, ready/running/blocked states, preemptive scheduling, and starvation.',
     [{'question': 'What resource is usually shared by threads in one process?', 'answer': 'The process address space, including its heap and global data.'}, {'question': 'What is a context switch?', 'answer': 'Saving one execution context and restoring another so the CPU can run different work.'}]),
    ('operating-systems-memory-sync', 'operating-systems', 'Memory, Synchronization, and Files', 'advanced',
     'Virtual memory gives processes isolated address spaces backed by physical memory and storage. Locks and coordination primitives protect shared state; file systems organize persistent data.',
     'Two threads incrementing the same counter need synchronization if the read-modify-write operation is not atomic.',
     'Review paging, page faults, deadlock conditions, mutexes, semaphores, race conditions, and file metadata.',
     [{'question': 'What causes a data race?', 'answer': 'Concurrent accesses to shared state without the required synchronization, where at least one access writes.'}, {'question': 'Name the four Coffman conditions for deadlock.', 'answer': 'Mutual exclusion, hold and wait, no preemption, and circular wait.'}]),
    ('computer-networks-layers', 'computer-networks', 'Network Layers and Addressing', 'beginner',
     'Layering separates responsibilities. IP addresses identify network interfaces for routing; ports identify transport endpoints. Encapsulation adds protocol metadata at each layer.',
     'A browser resolves a host name, opens a transport connection, and sends an HTTP request carried inside lower-layer packets.',
     'Know the responsibilities of link, internet, transport, and application layers; IPv4/IPv6; subnet masks; and MAC versus IP.',
     [{'question': 'What does a port number identify?', 'answer': 'An application or transport endpoint on a host, not the host itself.'}, {'question': 'What is the role of IP?', 'answer': 'Addressing and forwarding packets across interconnected networks.'}]),
    ('computer-networks-transport', 'computer-networks', 'Transport, DNS, and Web Protocols', 'advanced',
     'TCP provides an ordered reliable byte stream; UDP provides datagrams without TCP reliability guarantees. DNS maps names to records, while HTTP defines web request and response semantics.',
     'A DNS lookup can return an address record; an HTTPS session then protects HTTP traffic using TLS over a transport connection.',
     'Review TCP handshake and retransmission, UDP use cases, DNS caching, HTTP methods/status codes, TLS, and connection reuse.',
     [{'question': 'Does UDP guarantee delivery or order?', 'answer': 'No; applications that need such guarantees must provide them or choose another transport.'}, {'question': 'What does DNS primarily do?', 'answer': 'Resolves domain names to records such as IP addresses and service information.'}]),
    ('object-oriented-programming-foundations', 'object-oriented-programming', 'Classes, Encapsulation, and Composition', 'beginner',
     'A class defines a type; an object is an instance. Encapsulation protects invariants behind an interface. Composition builds behavior by combining collaborating objects.',
     'An Order can contain LineItem objects and expose add_item rather than allowing callers to mutate internal totals arbitrarily.',
     'Distinguish class and object, public interface and implementation, composition and inheritance, and high cohesion.',
     [{'question': 'What is encapsulation?', 'answer': 'Keeping representation details behind a controlled public interface.'}, {'question': 'When is composition useful?', 'answer': 'When behavior can be assembled from collaborators without forcing a rigid inheritance relationship.'}]),
    ('object-oriented-programming-polymorphism', 'object-oriented-programming', 'Inheritance, Polymorphism, and Design', 'advanced',
     'Polymorphism allows code to work through a shared contract while implementations vary. Inheritance models substitutable specializations, but excessive hierarchies couple code and obscure behavior.',
     'A payment workflow can call authorize on a PaymentMethod interface without knowing whether the implementation uses a card or a wallet.',
     'Review overriding versus overloading, substitutability, interfaces, dependency inversion, and favoring composition where appropriate.',
     [{'question': 'What is runtime polymorphism?', 'answer': 'Dispatching a call to an implementation based on the object’s runtime type through a shared contract.'}, {'question': 'What does the Liskov Substitution Principle require?', 'answer': 'Subtypes should be usable wherever the base abstraction is expected without breaking its behavioral promises.'}]),
    ('data-structures-algorithms-analysis', 'data-structures-algorithms', 'Complexity and Core Data Structures', 'beginner',
     'Complexity describes how resource use grows with input size. Arrays provide indexed access; linked structures support different insertion costs; stacks and queues encode order; hash maps support key lookup.',
     'A dictionary can count word frequencies in one pass, usually taking expected linear time in the number of words.',
     'Know Big-O, worst versus average case, arrays, linked lists, stacks, queues, hash tables, and space complexity.',
     [{'question': 'What does O(n) describe?', 'answer': 'A growth rate proportional to input size, ignoring constant factors and lower-order terms.'}, {'question': 'Which structure is LIFO?', 'answer': 'A stack: the most recently pushed item is removed first.'}]),
    ('data-structures-algorithms-advanced', 'data-structures-algorithms', 'Trees, Graphs, and Algorithmic Patterns', 'advanced',
     'Trees represent hierarchical relationships; graphs model arbitrary connections. Binary search, traversal, greedy choices, and dynamic programming solve distinct problem structures.',
     'Breadth-first search finds shortest paths in an unweighted graph by exploring vertices in layers.',
     'Review invariants, traversal complexity, binary-search boundaries, recurrence relations, memoization, and when greedy choice is justified.',
     [{'question': 'When does BFS find a shortest path?', 'answer': 'In an unweighted graph, BFS finds a path with the fewest edges.'}, {'question': 'What overlapping structure supports dynamic programming?', 'answer': 'Overlapping subproblems and optimal substructure.'}]),
    ('software-engineering-requirements', 'software-engineering', 'Requirements, Design, and Version Control', 'beginner',
     'Software engineering turns needs into maintainable systems through explicit requirements, modular design, collaboration, and controlled change. Version control records and coordinates source changes.',
     'A user story with acceptance criteria makes a feature observable and testable before implementation.',
     'Review functional versus non-functional requirements, modularity, code review, branching, commits, and traceability.',
     [{'question': 'What makes an acceptance criterion useful?', 'answer': 'It states an observable condition that can determine whether a requirement is met.'}, {'question': 'Why use version control?', 'answer': 'To record history, compare changes, collaborate, and recover earlier states.'}]),
    ('software-engineering-testing-delivery', 'software-engineering', 'Testing, Reliability, and Delivery', 'advanced',
     'Tests provide evidence at different scopes: unit, integration, and system. Continuous integration automates repeatable checks; observability helps diagnose production behavior.',
     'A service can run unit tests on each commit and integration tests against a temporary database before deployment.',
     'Know test isolation, boundary cases, regression testing, CI, deployment risk, monitoring, and incident learning.',
     [{'question': 'What does an integration test verify?', 'answer': 'That multiple components collaborate correctly across their boundaries.'}, {'question': 'What is a regression test?', 'answer': 'A test that guards against a previously fixed behavior failing again.'}]),
    ('computer-architecture-cpu', 'computer-architecture', 'CPU, Instructions, and Performance', 'beginner',
     'A CPU fetches, decodes, and executes instructions using registers and functional units. Performance depends on workload, instruction behavior, clocking, and stalls—not clock rate alone.',
     'A pipeline overlaps instruction stages, but a data dependency can delay a later instruction until its input is ready.',
     'Review registers, ISA, instruction cycle, pipelining, hazards, CPI, clock period, and Amdahl’s law.',
     [{'question': 'What is an instruction set architecture?', 'answer': 'The programmer-visible contract describing instructions, registers, and related machine behavior.'}, {'question': 'Why can a pipeline stall?', 'answer': 'Dependencies or resource and control hazards can prevent the next instruction from safely advancing.'}]),
    ('computer-architecture-memory', 'computer-architecture', 'Memory Hierarchy and I/O', 'advanced',
     'Caches exploit temporal and spatial locality to reduce average access time. Virtual memory, storage, and I/O systems trade capacity, latency, and cost.',
     'A loop over contiguous array elements often benefits from cache locality compared with pointer-chasing through scattered nodes.',
     'Review cache hit rate, locality, cache lines, associativity, virtual address translation, interrupts, and DMA.',
     [{'question': 'What is temporal locality?', 'answer': 'The tendency for recently accessed data or instructions to be accessed again soon.'}, {'question': 'Why use multiple cache levels?', 'answer': 'To balance fast low-capacity storage with larger but slower levels and main memory.'}]),
]


def _questions(topic_slug, rows, company=None):
    return [
        (topic_slug, company, prompt, options.split('|'), answer, explanation, difficulty)
        for prompt, options, answer, explanation, difficulty in rows
    ]


QUESTION_BANK = {
    'dbms-relational-sql': [
        ('Which clause filters rows before grouping?', 'WHERE|HAVING|ORDER BY|COMMIT', 0, 'WHERE filters input rows; HAVING filters groups after aggregation.', 'easy'),
        ('Which join preserves every row from the left table?', 'LEFT JOIN|INNER JOIN|CROSS JOIN|SELF JOIN', 0, 'LEFT JOIN retains all left-side rows and fills unmatched right-side columns with NULL.', 'easy'),
        ('What does COUNT(column) omit?', 'NULL values|Duplicate values|Negative values|Rows with text', 0, 'COUNT(column) counts non-NULL values; COUNT(*) counts rows.', 'easy'),
        ('Which constraint prevents duplicate non-NULL values in a column?', 'UNIQUE|CHECK|DEFAULT|FOREIGN KEY', 0, 'UNIQUE enforces distinct values according to the database’s NULL semantics.', 'easy'),
        ('Which statement adds a grouping key to an aggregate query?', 'GROUP BY|ORDER BY|HAVING|LIMIT', 0, 'GROUP BY forms groups over which aggregate functions are evaluated.', 'medium'),
        ('A foreign key normally references what?', 'A candidate or primary key in another table|Any display label|A query alias|An index name only', 0, 'A foreign key enforces a relationship to a referenced key.', 'medium'),
        ('What does a correlated subquery do?', 'References a value from the outer query|Always runs only once|Creates a permanent table|Locks every table', 0, 'A correlated subquery refers to columns from the surrounding query.', 'medium'),
        ('Which predicate tests for missing SQL values?', 'IS NULL|= NULL|IS EMPTY|NULL = TRUE', 0, 'SQL uses IS NULL because comparisons with NULL evaluate to unknown.', 'medium'),
        ('What is a window function useful for?', 'Calculating across related rows without collapsing them|Deleting duplicate tables|Defining a foreign key|Replacing every JOIN', 0, 'Window functions compute over a partition while retaining individual rows.', 'hard'),
        ('Why can NOT IN behave unexpectedly when its set includes NULL?', 'Three-valued logic can make the predicate unknown|It converts all values to zero|It forces a table scan|It changes the column type', 0, 'A NULL in the subquery can make non-matches evaluate to unknown; NOT EXISTS is often safer.', 'hard'),
    ],
    'dbms-design-transactions': [
        ('Which ACID property means all-or-nothing?', 'Atomicity|Consistency|Isolation|Durability', 0, 'Atomicity prevents a transaction from applying only part of its changes.', 'easy'),
        ('Which normal form requires atomic column values?', '1NF|2NF|3NF|BCNF', 0, 'First normal form disallows repeating groups and requires atomic values under the chosen model.', 'easy'),
        ('What does a database transaction commit indicate?', 'Its changes are accepted as a completed unit|Its locks are permanent|Its query plan is cached|Its rows become public', 0, 'Commit makes the transaction’s changes durable according to database guarantees.', 'easy'),
        ('Which anomaly can duplicate facts cause?', 'Update anomaly|Cache miss|Deadlock only|Packet loss', 0, 'Duplicated facts can require multiple edits and leave inconsistent values.', 'easy'),
        ('What does a B-tree index primarily help with?', 'Efficient ordered lookup and range access|Reducing every write cost|Encrypting table data|Removing constraints', 0, 'B-trees support ordered search and range scans in logarithmic height.', 'medium'),
        ('What is a dirty read?', 'Reading another transaction’s uncommitted change|Reading a cached value|Reading a NULL|Reading an indexed row', 0, 'A dirty read observes data that may later be rolled back.', 'medium'),
        ('What is a database execution plan?', 'The strategy chosen to execute a query|A schema migration history only|A transaction receipt|A backup archive', 0, 'The optimizer plan describes operations such as scans, joins, and index use.', 'medium'),
        ('Why use a composite index on (a,b)?', 'It can support predicates using the leading column prefix|It always indexes b independently|It removes the need for statistics|It makes a table immutable', 0, 'A composite index is ordered by its columns and is especially useful from its leading prefix.', 'medium'),
        ('What does serializable isolation aim to guarantee?', 'Outcome equivalent to some serial transaction order|No transaction can wait|Every read uses an index|All writes happen simultaneously', 0, 'Serializable is the strongest standard isolation level, preventing outcomes inconsistent with a serial order.', 'hard'),
        ('Why can an index slow write-heavy workloads?', 'Index entries also need maintenance on data changes|Indexes disable transactions|Indexes remove the buffer cache|Every insert becomes a full backup', 0, 'Insert, update, and delete operations may require extra index work and storage.', 'hard'),
    ],
    'operating-systems-processes': [
        ('Which is generally true of threads in one process?', 'They share the process address space|Each has a separate executable file|They cannot run concurrently|They share no resources', 0, 'Threads share process memory while retaining their own execution state such as stacks.', 'easy'),
        ('What state is a process in while waiting for disk input?', 'Blocked|Running|Ready|Terminated', 0, 'A blocked process waits for an event and is not eligible to use the CPU yet.', 'easy'),
        ('What is preemptive scheduling?', 'The OS may interrupt a running task to schedule another|A task must release the CPU voluntarily|Only one process exists|Tasks execute in source order', 0, 'Preemption lets the scheduler take CPU control, often for fairness or responsiveness.', 'easy'),
        ('What does a context switch save and restore?', 'Execution state between tasks|Only a file name|The entire disk|Network DNS records', 0, 'The OS saves register and scheduling state for one task and restores another.', 'easy'),
        ('Which is an example of a scheduling policy?', 'Round robin|Normalization|Binary search|DNS recursion', 0, 'Round robin allocates time slices cyclically among runnable tasks.', 'medium'),
        ('What is starvation in scheduling?', 'A task waits indefinitely for required service|A process uses no memory|A CPU has no instructions|A thread exits cleanly', 0, 'Starvation occurs when a task is continually denied resources or CPU time.', 'medium'),
        ('What does a system call provide?', 'A controlled interface to kernel services|A CPU cache line|A SQL constraint|A compiler warning', 0, 'System calls let user programs request privileged OS operations.', 'medium'),
        ('What is a zombie process?', 'A terminated process whose exit status has not been collected|A blocked thread|A process with no parent ever|A process using virtual memory', 0, 'A zombie has exited but retains a process-table entry until its parent reaps it.', 'medium'),
        ('Why does a context switch have overhead?', 'It consumes time and may disrupt caches and pipelines|It always erases memory|It increases clock frequency|It removes all locks', 0, 'Switching tasks costs CPU work and can reduce locality.', 'hard'),
        ('Which statement about concurrency and parallelism is accurate?', 'Concurrency organizes overlapping progress; parallelism executes simultaneously|They are identical terms|Concurrency requires multiple CPUs|Parallelism is only a database feature', 0, 'Concurrent tasks may interleave on one CPU; parallel work runs at the same time on multiple execution units.', 'hard'),
    ],
    'operating-systems-memory-sync': [
        ('What is virtual memory?', 'A per-process address-space abstraction backed by memory and storage|A CPU instruction set|A file permission|A network protocol', 0, 'Virtual memory maps process addresses to physical frames and may use storage for backing.', 'easy'),
        ('What is a page fault?', 'A required virtual-memory page is not currently mapped as present|A syntax error|A lost network packet|A disk partition', 0, 'A page fault traps to the OS to resolve an address translation or access violation.', 'easy'),
        ('What is a race condition?', 'Behavior depends on the timing of unsynchronized operations|A faster CPU clock|A process priority|A disk queue', 0, 'A race occurs when interleaving affects outcomes because shared access is not coordinated.', 'easy'),
        ('What is a mutex used for?', 'Mutual exclusion around shared state|Address translation|File compression|Process creation only', 0, 'A mutex allows one owner at a time in a critical section.', 'easy'),
        ('Which condition is necessary for deadlock?', 'Circular wait|Cache locality|Preemption always available|A single thread with no resources', 0, 'Circular wait is one of the four Coffman conditions for deadlock.', 'medium'),
        ('What is a semaphore?', 'A synchronization primitive using a counter and operations|A page-table entry|A CPU register|A file-system block', 0, 'A semaphore coordinates access or signals events using wait and post operations.', 'medium'),
        ('What does a TLB cache?', 'Recent virtual-to-physical address translations|SQL query results|File names|CPU branch history only', 0, 'A translation lookaside buffer speeds up address translation by caching page-table entries.', 'medium'),
        ('What is thrashing?', 'Excessive paging that leaves little time for useful work|A CPU arithmetic operation|A deadlock prevention method|A file allocation technique', 0, 'Thrashing occurs when memory pressure causes continual page-in/page-out activity.', 'medium'),
        ('What property does a condition variable provide?', 'Threads can wait for a predicate while releasing and reacquiring a lock|It automatically makes data atomic|It replaces memory protection|It prevents every deadlock', 0, 'Condition-variable waits coordinate on a predicate and must generally be checked in a loop under a mutex.', 'hard'),
        ('Why should locks be acquired in a consistent global order?', 'To prevent circular wait among competing threads|To increase page size|To guarantee lock-free code|To disable scheduling', 0, 'A consistent lock order prevents cycles in the wait-for graph.', 'hard'),
    ],
    'computer-networks-layers': [
        ('Which layer routes IP packets between networks?', 'Internet/network layer|Application layer|Presentation layer|User-interface layer', 0, 'IP routing operates at the internet/network layer.', 'easy'),
        ('What does a MAC address identify in common LAN framing?', 'A link-layer interface address|A DNS name|A TCP connection|A web resource', 0, 'MAC addresses are used for link-layer delivery on a local network segment.', 'easy'),
        ('Which protocol maps an IPv4 address to a local link address?', 'ARP|HTTP|DNS|SMTP', 0, 'ARP resolves an IPv4 address to a link-layer address on a local network.', 'easy'),
        ('What does a subnet mask/prefix describe?', 'Which address bits identify the network prefix|The TCP payload size|The DNS cache lifetime|The Wi-Fi password', 0, 'A prefix length separates network and host portions of an IP address.', 'easy'),
        ('Which transport protocol uses port numbers?', 'TCP and UDP|Only Ethernet|Only ARP|Only DNS records', 0, 'TCP and UDP use ports to identify application endpoints.', 'medium'),
        ('What is encapsulation in networking?', 'Wrapping data with layer-specific headers as it moves down the stack|Compressing every message|Encrypting all packets|Replacing IP with a URL', 0, 'Each layer adds control information needed by its peer layer.', 'medium'),
        ('What does a router normally use to forward an IP packet?', 'Destination IP and routing table|HTML title|Source-code line number|TCP application name only', 0, 'Routers consult the destination prefix and routing table to choose a next hop.', 'medium'),
        ('What does DHCP commonly provide to a host?', 'Network configuration such as an IP address|A web page|A TLS certificate|A database transaction', 0, 'DHCP leases network settings such as address, gateway, and DNS servers.', 'medium'),
        ('What is MTU?', 'Maximum transmission unit for a link-layer packet payload/frame context|A DNS record type|A TCP handshake flag|A route metric only', 0, 'MTU limits the packet/frame size supported without fragmentation on a link.', 'hard'),
        ('Why can NAT complicate end-to-end connectivity?', 'It rewrites address/port mappings and often requires state or traversal|It replaces all routing|It makes DNS authoritative|It disables IP addressing', 0, 'Address translation changes endpoint visibility and typically maintains mapping state.', 'hard'),
    ],
    'computer-networks-transport': [
        ('Which transport offers an ordered reliable byte stream?', 'TCP|UDP|ARP|ICMP', 0, 'TCP provides reliable, ordered byte-stream delivery.', 'easy'),
        ('What is the purpose of DNS?', 'Resolve names and other records|Encrypt files|Schedule CPU tasks|Assign source-code types', 0, 'DNS is a distributed naming system that returns records for queried names.', 'easy'),
        ('Which HTTP method is conventionally used to retrieve a representation?', 'GET|PATCH|CONNECT only|TRACE only', 0, 'GET requests a representation and is defined as a safe method.', 'easy'),
        ('What does HTTPS add to HTTP?', 'TLS protection for the connection|A different SQL engine|A routing table|Guaranteed zero latency', 0, 'HTTPS uses TLS to provide confidentiality, integrity, and authenticated endpoints when correctly configured.', 'easy'),
        ('What does TCP’s three-way handshake establish?', 'Connection state and initial sequence synchronization|A DNS zone|A Wi-Fi channel|An HTTP response body', 0, 'SYN, SYN-ACK, ACK synchronize sequence state and establish a TCP connection.', 'medium'),
        ('What does an HTTP 404 status indicate?', 'The requested resource was not found at that endpoint|The request succeeded with content|The server is always offline|A DNS record expired', 0, '404 indicates that the server did not find a current representation for the target resource.', 'medium'),
        ('What does a DNS TTL influence?', 'How long a cached record may be reused|TCP window size|File permissions|TLS cipher strength', 0, 'TTL guides caching resolvers on how long to retain a DNS record.', 'medium'),
        ('Why can UDP be useful for real-time media?', 'It avoids TCP retransmission/order behavior that can add latency|It guarantees every packet|It encrypts audio automatically|It replaces IP routing', 0, 'Applications may prefer timely datagrams and handle loss or ordering at the application layer.', 'medium'),
        ('What does TLS certificate validation help verify?', 'The server identity for the requested host and trust chain|The web page is bug-free|The DNS answer is always fresh|The CPU has secure boot', 0, 'Certificate validation binds a public key to an identity under a trusted chain and hostname checks.', 'hard'),
        ('What is HTTP idempotence?', 'Repeating an operation has the same intended effect as doing it once|Every request is encrypted|Every response is cached|A request has no body', 0, 'An idempotent method can be repeated without changing the intended result beyond the first application.', 'hard'),
    ],
    'object-oriented-programming-foundations': [
        ('What is an object?', 'An instance with state and behavior defined by a type|A compiler warning|A database index|A network packet', 0, 'Objects are runtime instances that combine data and operations in object-oriented models.', 'easy'),
        ('What is a constructor commonly responsible for?', 'Establishing a valid initial object state|Destroying the operating system|Scheduling threads|Creating a database backup', 0, 'Construction initializes an object and can enforce its invariants.', 'easy'),
        ('What does encapsulation protect?', 'Internal representation behind a public interface|All code from testing|A CPU from heat|A SQL query from parsing', 0, 'Encapsulation limits direct access to implementation details.', 'easy'),
        ('What is composition?', 'Building an object from collaborating objects|Overriding every method|Copying a class name|A kind of loop', 0, 'Composition represents a has-a relationship and delegates work to components.', 'easy'),
        ('What does an interface describe?', 'A contract of operations without requiring one implementation|A specific object address|A SQL row|A build artifact', 0, 'An interface defines a contract that implementations can satisfy.', 'medium'),
        ('What is cohesion?', 'How closely related a module’s responsibilities are|The number of code lines|The number of subclasses|The speed of a CPU', 0, 'High cohesion means a module focuses on related responsibilities.', 'medium'),
        ('Why prefer immutable value objects when practical?', 'They reduce unexpected state changes and simplify reasoning|They make all code faster|They remove the need for validation|They guarantee network security', 0, 'Immutable values are easier to share safely because their state cannot change after construction.', 'medium'),
        ('What does dependency injection do?', 'Supplies a component’s dependencies from outside its implementation|Compiles code at runtime|Stores passwords in source|Deletes unused classes', 0, 'Dependency injection separates construction from use and supports substitutable collaborators.', 'medium'),
        ('What does the Single Responsibility Principle suggest?', 'A module should have one coherent reason to change|Each class must have one line|All methods must be static|A project must use one language', 0, 'The principle encourages grouping behavior around a focused responsibility.', 'hard'),
        ('What is a common cost of deep inheritance hierarchies?', 'Tight coupling and difficult-to-predict behavior|Automatic memory safety|Elimination of tests|Guaranteed reuse without trade-offs', 0, 'Deep hierarchies can make behavior and change impact harder to reason about.', 'hard'),
    ],
    'object-oriented-programming-polymorphism': [
        ('What does method overriding do?', 'A subtype supplies behavior for an inherited operation|A variable changes its name|A database creates an index|A loop repeats', 0, 'Overriding provides a subtype-specific implementation of an inherited method.', 'easy'),
        ('What does polymorphism enable?', 'Different implementations to be used through a common contract|Only one object type per program|Automatic schema normalization|Removal of all interfaces', 0, 'Polymorphism lets clients rely on a shared abstraction while implementations vary.', 'easy'),
        ('What is dynamic dispatch?', 'Selecting an overridden method implementation at runtime|Sorting a list at compile time|Loading a database row|Converting a URL to an IP', 0, 'Dynamic dispatch uses the runtime receiver type to choose an implementation.', 'easy'),
        ('What does an abstract class commonly provide?', 'A shared base contract and possibly common implementation|Only database rows|A network route|A compiled executable only', 0, 'Abstract classes can define common behavior and require subclasses to implement operations.', 'easy'),
        ('What is the Liskov Substitution Principle about?', 'Behaviorally valid substitutability of subtypes|Replacing every database|Changing all method names|Avoiding polymorphism', 0, 'Subtypes should preserve the behavioral expectations of their base abstractions.', 'medium'),
        ('What is an example of compile-time polymorphism in some languages?', 'Function or operator overloading|Virtual dispatch only|DNS resolution|Process scheduling', 0, 'Overloaded operations are selected using compile-time signatures in languages that support them.', 'medium'),
        ('Why should a subtype not strengthen a method precondition?', 'It can reject inputs accepted by the base contract|It improves substitutability|It guarantees faster code|It changes memory layout only', 0, 'Stronger preconditions break callers that validly rely on the base type contract.', 'medium'),
        ('What does Dependency Inversion encourage?', 'High-level policy depends on abstractions rather than concrete details|Every class constructs all dependencies|All methods are global|Tests use production data', 0, 'The principle decouples policy from implementation through stable abstractions.', 'medium'),
        ('When is composition often preferable to inheritance?', 'When behavior should be assembled without claiming subtype substitutability|Whenever a type has methods|Only for immutable types|Never in object-oriented design', 0, 'Composition avoids an artificial subtype relationship and often reduces coupling.', 'hard'),
        ('What is a fragile base class problem?', 'A base-class change unexpectedly breaks subclasses|A class has no comments|An interface has one method|A test is deterministic', 0, 'Subclass behavior can depend on implementation details of a base class that later change.', 'hard'),
    ],
    'data-structures-algorithms-analysis': [
        ('Which structure gives direct indexed access?', 'Array|Queue|Stack|Binary heap only', 0, 'Arrays support direct access by index in constant time.', 'easy'),
        ('Which structure is FIFO?', 'Queue|Stack|Set|Call frame', 0, 'A queue removes items in first-in, first-out order.', 'easy'),
        ('What is the typical expected lookup time of a well-distributed hash table?', 'O(1)|O(log n) always|O(n log n)|O(2^n)', 0, 'Expected hash lookup is constant time under suitable hashing and load assumptions.', 'easy'),
        ('What does O(log n) commonly describe?', 'Binary search on a sorted random-access collection|Scanning every item|Generating all subsets|Comparing each pair', 0, 'Binary search halves the remaining search interval each step.', 'easy'),
        ('What is the worst-case time to search an unsorted array?', 'O(n)|O(1)|O(log log n)|O(n!)', 0, 'In the worst case every element must be inspected.', 'medium'),
        ('What does a stable sorting algorithm preserve?', 'Relative order of equal-key elements|Original memory addresses|A sorted array’s capacity|Unique values only', 0, 'Stability keeps equal-key items in their original relative order.', 'medium'),
        ('What is the average time complexity of merge sort?', 'O(n log n)|O(n^2)|O(log n)|O(1)', 0, 'Merge sort divides the input and merges levels of total linear work.', 'medium'),
        ('What is a heap useful for?', 'Repeatedly retrieving an extreme-priority element|Constant-time arbitrary middle access|Checking string spelling|Representing only a graph path', 0, 'A heap supports efficient insertion and removal of the highest- or lowest-priority item.', 'medium'),
        ('Why analyze amortized complexity?', 'To bound average cost over a sequence despite occasional expensive operations|To ignore worst-case behavior entirely|To measure only memory|To compare source-code length', 0, 'Amortized analysis spreads occasional costly operations over a sequence of operations.', 'hard'),
        ('What is a loop invariant?', 'A property true before and after each iteration that supports correctness reasoning|A compiler optimization flag|A database lock|A variable that never changes', 0, 'A maintained invariant helps prove initialization, preservation, and termination correctness.', 'hard'),
    ],
    'data-structures-algorithms-advanced': [
        ('Which traversal explores a graph level by level?', 'Breadth-first search|Depth-first search only|Heapify|Quickselect', 0, 'BFS uses a queue to explore nodes by distance in edges.', 'easy'),
        ('What does a topological ordering require?', 'A directed acyclic graph|Any undirected graph|A complete binary tree|A sorted array', 0, 'A topological order exists for DAGs and places each prerequisite before its dependent.', 'easy'),
        ('What is memoization?', 'Caching results of subproblems to avoid repeated computation|Sorting each input twice|Deleting recursion|Compressing source code', 0, 'Memoization stores computed subproblem results for reuse.', 'easy'),
        ('When is binary search valid?', 'The search predicate partitions the range monotonically|The collection must contain duplicates|The data must be a graph|Every comparison is constant time', 0, 'Binary search needs an ordered or monotone predicate so half the range can be discarded safely.', 'easy'),
        ('What is a minimum spanning tree?', 'A minimum-weight tree connecting every vertex of a connected weighted undirected graph|A shortest path from one root|A sorted edge list only|A directed cycle', 0, 'An MST spans all vertices with minimum total edge weight and no cycles.', 'medium'),
        ('What does Dijkstra’s algorithm require for its usual correctness?', 'Non-negative edge weights|A complete graph|Equal edge weights|No source vertex', 0, 'Negative edges can invalidate Dijkstra’s greedy settling rule.', 'medium'),
        ('What is the purpose of a union-find structure?', 'Track disjoint sets with efficient union and find operations|Find string prefixes|Maintain a sorted queue|Compute matrix inverses', 0, 'Disjoint-set union supports connectivity and cycle checks in near-constant amortized time.', 'medium'),
        ('What is a greedy-choice proof needed for?', 'Showing local choices can lead to a globally optimal solution|Proving any loop terminates|Sorting all inputs|Replacing test cases', 0, 'Greedy algorithms need a correctness argument that local choices preserve an optimal solution.', 'medium'),
        ('What does Bellman-Ford support that Dijkstra does not?', 'Negative edge weights and detection of reachable negative cycles|Only unweighted BFS|Constant-time all-pairs paths|Sorting vertices by label', 0, 'Bellman-Ford relaxes edges repeatedly and can detect reachable negative cycles.', 'hard'),
        ('What is the time complexity of Floyd-Warshall?', 'O(V^3)|O(V+E)|O(log V)|O(E log V)', 0, 'It considers each vertex as an intermediate for every source-destination pair.', 'hard'),
    ],
    'software-engineering-requirements': [
        ('Which is a non-functional requirement?', 'The service should respond within an agreed latency|A user can reset a password|A report can be exported|An order can be cancelled', 0, 'Latency is a quality attribute; the other examples describe behaviors.', 'easy'),
        ('What does a version-control commit represent?', 'A recorded change set in project history|A production deployment automatically|A database backup|A user requirement only', 0, 'A commit records a snapshot/change with metadata in version history.', 'easy'),
        ('What is the goal of code review?', 'Improve correctness, clarity, and shared understanding|Replace all automated tests|Guarantee no future bugs|Avoid requirements', 0, 'Review provides human feedback and knowledge sharing but does not guarantee defect-free software.', 'easy'),
        ('What does modularity aim to improve?', 'Separation of concerns and changeability|The number of global variables|Network bandwidth|CPU clock speed', 0, 'Modules isolate responsibilities and reduce the scope of change.', 'easy'),
        ('What is a use case?', 'A description of an actor’s goal and system interactions|A code formatter|A database index|A network handshake', 0, 'Use cases describe interactions that accomplish a user or system goal.', 'medium'),
        ('What does a Git merge do?', 'Integrates histories from different branches|Deletes all remote history|Encrypts a repository|Runs production tests only', 0, 'Merge combines branch histories, sometimes requiring conflict resolution.', 'medium'),
        ('What is technical debt?', 'Future change cost caused by expedient design or implementation choices|A server invoice only|A count of source lines|A test coverage percentage', 0, 'Technical debt describes trade-offs that may increase future maintenance cost.', 'medium'),
        ('Why define acceptance criteria?', 'Make expected behavior clear and verifiable|Avoid all stakeholder discussion|Choose a programming language|Replace production monitoring', 0, 'Criteria provide observable conditions for deciding whether work meets the requirement.', 'medium'),
        ('What is an architectural quality attribute?', 'A system property such as scalability or availability|A variable name|A commit message|A unit-test fixture only', 0, 'Quality attributes describe system-wide properties and constraints.', 'hard'),
        ('What does coupling measure?', 'How strongly modules depend on one another|How many tests pass|How long a method is|How much disk is free', 0, 'High coupling increases the impact of changes across module boundaries.', 'hard'),
    ],
    'software-engineering-testing-delivery': [
        ('What does a unit test usually focus on?', 'A small unit in isolation|The entire production network|A full customer journey only|A server rack', 0, 'Unit tests target a small unit and often isolate collaborators.', 'easy'),
        ('What is a regression test?', 'A test that guards against a previously fixed behavior failing again|A production rollback|A performance benchmark only|A source-control branch', 0, 'Regression tests preserve behavior that could break during later changes.', 'easy'),
        ('What does continuous integration automate?', 'Integrating changes and running repeatable checks frequently|Only manual deployment|Writing all code automatically|Replacing source control', 0, 'CI builds and tests changes in a repeatable pipeline.', 'easy'),
        ('What is a test fixture?', 'Controlled setup data and conditions for a test|A production secret|A code compiler|A database index', 0, 'Fixtures establish predictable state for a test case.', 'easy'),
        ('What does a high code coverage percentage prove?', 'Only that code was executed by tests, not that assertions are adequate|That the program is bug-free|That requirements are correct|That deployment is safe', 0, 'Coverage shows execution extent but says little about assertion quality or untested behavior.', 'medium'),
        ('What is an integration test?', 'A test of interactions across component boundaries|A test of one pure function only|A source formatter|A CPU test', 0, 'Integration tests check multiple components working together.', 'medium'),
        ('Why test boundary values?', 'Errors often occur at limits and transitions|They always run faster|They remove the need for normal cases|They ensure all code is secure', 0, 'Boundaries expose off-by-one and range-validation defects.', 'medium'),
        ('What is observability?', 'Ability to infer internal system state from outputs such as logs, metrics, and traces|A user-interface color|A static type|A build artifact', 0, 'Observability supports understanding system behavior from its emitted signals.', 'medium'),
        ('What is a canary deployment?', 'Gradually expose a change to a small subset and observe it|Deploy only to developer laptops|Skip health checks|Replace a database schema instantly', 0, 'Canary releases limit initial exposure and provide production evidence before wider rollout.', 'hard'),
        ('What is a flaky test?', 'A test whose result varies without a relevant code change|A test with no assertions ever|A test that runs only once|A security test', 0, 'Flaky tests undermine trust because they pass and fail nondeterministically.', 'hard'),
    ],
    'computer-architecture-cpu': [
        ('What is a CPU register?', 'Small, fast storage directly used by the processor|A hard-drive partition|A network address|A database column', 0, 'Registers hold operands, addresses, and control state close to execution units.', 'easy'),
        ('What is an ISA?', 'The programmer-visible instruction set and machine-state contract|A memory chip type|A network routing protocol|An operating-system scheduler', 0, 'An ISA defines instructions, registers, and observable execution behavior.', 'easy'),
        ('What does a program counter hold?', 'The address of the next instruction to fetch or execute|The current file size|A cache hit count only|A network port', 0, 'The program counter tracks the instruction stream position.', 'easy'),
        ('What is pipelining?', 'Overlapping stages of multiple instructions|Running only one instruction per program|Compressing machine code|Moving data to disk', 0, 'Pipelining increases throughput by overlapping instruction stages.', 'easy'),
        ('What is a data hazard?', 'An instruction depends on a result not yet available|A missing database row|A DNS error|A corrupted source file', 0, 'Dependencies can require forwarding or stalls before a consumer proceeds.', 'medium'),
        ('What does CPI mean?', 'Average clock cycles per instruction|Cache pages indexed|Compiler program interface|Cycles per interrupt only', 0, 'CPI is a performance measure related to cycles used per instruction.', 'medium'),
        ('What is Amdahl’s law used to reason about?', 'Limits on total speedup when only part of a workload is improved|Memory addressing only|TCP throughput|SQL indexing', 0, 'Amdahl’s law accounts for the unspeeded fraction of a workload.', 'medium'),
        ('What can a branch misprediction cause?', 'Pipeline work to be discarded and refetched|A file to become immutable|A cache to grow|A SQL join to disappear', 0, 'A wrong predicted control path may require flushing speculative work.', 'medium'),
        ('Why may higher clock frequency not mean proportionally faster execution?', 'Instruction count, CPI, memory stalls, and workload also matter|Frequency is unrelated to time|Every program uses one instruction|Caches stop working at high frequency', 0, 'Execution time depends on instruction count, cycles per instruction, and clock period.', 'hard'),
        ('What is superscalar execution?', 'Issuing multiple independent instructions in one cycle|Using multiple file systems|A CPU without registers|A form of DNS caching', 0, 'Superscalar CPUs can dispatch multiple instructions per cycle when dependencies allow.', 'hard'),
    ],
    'computer-architecture-memory': [
        ('Which memory is generally closest and fastest to a CPU core?', 'Registers|Hard disk|Remote object storage|Optical media', 0, 'Registers are directly inside the processor core and have very low access latency.', 'easy'),
        ('What does a cache hit mean?', 'Requested data was found in the cache|The CPU missed an instruction|A disk was formatted|A network request timed out', 0, 'A cache hit avoids accessing a slower level for that item.', 'easy'),
        ('What is spatial locality?', 'Nearby addresses are likely to be accessed soon|Old data is never reused|Every address is random|A process has one thread', 0, 'Sequential access often benefits because nearby bytes share cache lines.', 'easy'),
        ('What is a cache line?', 'A transfer/allocation unit of data stored in a cache|A CPU instruction|A database record|A DNS response', 0, 'Caches move data in fixed-size blocks called cache lines or blocks.', 'easy'),
        ('What does cache associativity describe?', 'Where a memory block may be placed among cache sets/ways|How fast a CPU clock runs|The size of an instruction|A page permission', 0, 'Associativity determines the set of locations eligible for a cache block.', 'medium'),
        ('What is a page table used for?', 'Mapping virtual pages to physical frames and attributes|Scheduling disk writes only|Sorting machine instructions|Resolving domain names', 0, 'Page tables contain virtual-to-physical mappings and access permissions.', 'medium'),
        ('What is DMA?', 'Direct Memory Access by a device/controller with limited CPU involvement|A CPU arithmetic instruction|A cache replacement policy|A network name', 0, 'DMA can transfer data between a device and memory without CPU copying every byte.', 'medium'),
        ('What is a cache miss penalty?', 'Extra time to fetch data from a slower memory level|A compiler error|The size of a page table|A disk permission', 0, 'A miss requires retrieval from a lower, slower hierarchy level.', 'medium'),
        ('What is write-through cache policy?', 'Writes update the cache and the next lower level promptly|Writes never reach memory|Reads bypass all caches|A page is written to source code', 0, 'Write-through propagates writes to lower memory, simplifying some coherence choices at added traffic cost.', 'hard'),
        ('Why can pointer-heavy traversal be slow despite O(n) complexity?', 'Poor locality can cause frequent cache misses|Big-O guarantees memory locality|Pointers disable the CPU|Arrays cannot be cached', 0, 'Asymptotic complexity ignores memory access patterns and cache behavior.', 'hard'),
    ],
}


COMPANIES = [
    ('infosys', 'Infosys', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Quantitative aptitude', 'Logical reasoning', 'Verbal communication', 'Programming fundamentals'], 1),
    ('tcs', 'TCS', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Quantitative aptitude', 'Logical reasoning', 'Verbal ability', 'Programming and problem solving'], 2),
    ('wipro', 'Wipro', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Numerical reasoning', 'Verbal ability', 'Analytical reasoning', 'Programming fundamentals'], 3),
    ('accenture', 'Accenture', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Quantitative aptitude', 'Logical reasoning', 'Communication', 'Technical problem solving'], 4),
    ('cognizant', 'Cognizant', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Quantitative aptitude', 'Reasoning', 'English communication', 'Programming and SQL'], 5),
    ('capgemini', 'Capgemini', 'Practice roadmap for technical and entry-level placement preparation. Content here is independently authored practice material, not an official company syllabus or verified past paper.', ['Quantitative aptitude', 'Logical reasoning', 'Verbal ability', 'Coding and core CS'], 6),
]

ROADMAP = [
    {'slug': 'aptitude', 'title': 'Aptitude and reasoning', 'detail': 'Practice timed numerical, verbal, and logical reasoning using the Aptitude Preparation module.'},
    {'slug': 'programming-dsa', 'title': 'Programming and DSA', 'detail': 'Review language fundamentals and solve data-structure problems in the Coding Arena.'},
    {'slug': 'core-cs', 'title': 'Core CS and SQL', 'detail': 'Study databases, operating systems, networks, OOP, software engineering, and architecture.'},
    {'slug': 'interview-prep', 'title': 'Technical and HR interview preparation', 'detail': 'Rehearse project explanations, fundamentals, communication, and behavioral examples.'},
]


def seed_part3(apps, schema_editor):
    Subject = apps.get_model('portal', 'CoreSubject')
    Topic = apps.get_model('portal', 'CoreTopic')
    Question = apps.get_model('portal', 'CoreQuestion')
    Company = apps.get_model('portal', 'CompanyPreparation')
    for slug, title, description, order in SUBJECTS:
        Subject.objects.get_or_create(
            slug=slug,
            defaults={'title': title, 'description': description, 'display_order': order, 'is_active': True},
        )
    for slug, subject_slug, title, level, explanation, example, notes, interviews in TOPICS:
        subject = Subject.objects.get(slug=subject_slug)
        topic, _ = Topic.objects.get_or_create(
            slug=slug,
            defaults={
                'subject': subject,
                'title': title,
                'level': level,
                'explanation': explanation,
                'practical_example': example,
                'revision_notes': notes,
                'interview_questions': interviews,
                'display_order': 1 if level == 'beginner' else 2,
                'is_active': True,
            },
        )
        for prompt, options, correct, explanation, difficulty in QUESTION_BANK[slug]:
            Question.objects.get_or_create(
                topic=topic,
                company=None,
                prompt=prompt,
                defaults={
                    'options': options,
                    'correct_option': correct,
                    'explanation': explanation,
                    'difficulty': difficulty,
                    'source_label': 'Practice question',
                    'is_active': True,
                },
            )
    for slug, name, overview, aptitude_topics, order in COMPANIES:
        Company.objects.get_or_create(
            slug=slug,
            defaults={
                'name': name,
                'overview': overview,
                'roadmap': ROADMAP,
                'aptitude_topics': aptitude_topics,
                'interview_questions': [
                    {'question': 'Walk me through a project you built and one engineering trade-off you made.', 'answer': 'Describe the problem, your contribution, an evidence-based decision, and what you learned.'},
                    {'question': 'How do you investigate a defect you cannot reproduce immediately?', 'answer': 'Gather exact conditions and logs, reduce variables, reproduce safely, and add a regression test after fixing it.'},
                    {'question': 'How do you handle a disagreement on a technical approach?', 'answer': 'Clarify the shared goal, compare evidence and trade-offs, and document a decision respectfully.'},
                ],
                'display_order': order,
                'is_active': True,
            },
        )
    # Company-tagged questions are explicitly practice material, not purported past exam questions.
    company_practice = [
        ('What should a reliable SQL transaction do when its second update fails?', 'Commit the first update anyway|Roll back the related changes|Disable constraints|Retry forever', 1, 'Atomicity means the grouped changes succeed together or are rolled back.', 'medium', 'dbms-design-transactions'),
        ('Which structure is appropriate for processing tasks in arrival order?', 'Queue|Stack|Binary search tree only|Hash function', 0, 'A queue models first-in, first-out processing.', 'easy', 'data-structures-algorithms-analysis'),
        ('What is the safest first step when a production defect is reported?', 'Collect symptoms and reproducible evidence|Make an unreviewed change immediately|Delete logs|Assume the user is mistaken', 0, 'Evidence narrows the cause and supports a verifiable, low-risk fix.', 'easy', 'software-engineering-testing-delivery'),
        ('Which protocol provides a reliable ordered byte stream?', 'TCP|UDP|ARP|DHCP', 0, 'TCP provides reliable, ordered byte-stream delivery.', 'easy', 'computer-networks-transport'),
        ('What is a useful property of a well-designed function?', 'A clear responsibility and observable contract|Hidden global side effects|Unbounded inputs by default|No tests possible', 0, 'A focused function with an explicit contract is easier to understand and test.', 'easy', 'object-oriented-programming-foundations'),
    ]
    for slug, name, _, _, _ in COMPANIES:
        company = Company.objects.get(slug=slug)
        for prompt, options, correct, explanation, difficulty, topic_slug in company_practice:
            topic = Topic.objects.get(slug=topic_slug)
            Question.objects.get_or_create(
                topic=topic,
                company=company,
                prompt=prompt,
                defaults={
                    'options': options.split('|'),
                    'correct_option': correct,
                    'explanation': explanation,
                    'difficulty': difficulty,
                    'source_label': 'Company preparation practice question',
                    'is_active': True,
                },
            )


class Migration(migrations.Migration):
    dependencies = [
        ('portal', '0010_technical_part_two'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CompanyPreparation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(max_length=40, unique=True)),
                ('name', models.CharField(max_length=100)),
                ('overview', models.TextField()),
                ('roadmap', models.JSONField(blank=True, default=list)),
                ('aptitude_topics', models.JSONField(blank=True, default=list)),
                ('interview_questions', models.JSONField(blank=True, default=list)),
                ('display_order', models.PositiveSmallIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={'ordering': ['display_order', 'name']},
        ),
        migrations.CreateModel(
            name='CoreSubject',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(max_length=60, unique=True)),
                ('title', models.CharField(max_length=120)),
                ('description', models.TextField()),
                ('display_order', models.PositiveSmallIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={'ordering': ['display_order', 'title']},
        ),
        migrations.CreateModel(
            name='CoreTopic',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(max_length=90, unique=True)),
                ('title', models.CharField(max_length=160)),
                ('level', models.CharField(choices=[('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')], default='beginner', max_length=16)),
                ('explanation', models.TextField()),
                ('practical_example', models.TextField(blank=True)),
                ('revision_notes', models.TextField(blank=True)),
                ('interview_questions', models.JSONField(blank=True, default=list)),
                ('display_order', models.PositiveSmallIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
                ('subject', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='topics', to='portal.coresubject')),
            ],
            options={'ordering': ['subject__display_order', 'display_order', 'title']},
        ),
        migrations.CreateModel(
            name='CoreQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('prompt', models.TextField()),
                ('options', models.JSONField()),
                ('correct_option', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(3)])),
                ('explanation', models.TextField()),
                ('difficulty', models.CharField(choices=[('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')], default='medium', max_length=10)),
                ('source_label', models.CharField(default='Practice question', max_length=80)),
                ('is_active', models.BooleanField(default=True)),
                ('company', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='questions', to='portal.companypreparation')),
                ('topic', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='questions', to='portal.coretopic')),
            ],
            options={'ordering': ['topic__subject__display_order', 'topic__display_order', 'id']},
        ),
        migrations.CreateModel(
            name='CoreTopicProgress',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('completed', models.BooleanField(default=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('topic', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='student_progress', to='portal.coretopic')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='core_topic_progress', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-updated_at']},
        ),
        migrations.AddConstraint(
            model_name='coretopicprogress',
            constraint=models.UniqueConstraint(fields=('user', 'topic'), name='unique_core_topic_progress'),
        ),
        migrations.CreateModel(
            name='CompanyPreparationProgress',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('section_slug', models.SlugField(max_length=80)),
                ('completed', models.BooleanField(default=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('company', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='student_progress', to='portal.companypreparation')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='company_preparation_progress', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-updated_at']},
        ),
        migrations.AddConstraint(
            model_name='companypreparationprogress',
            constraint=models.UniqueConstraint(fields=('user', 'company', 'section_slug'), name='unique_company_preparation_progress'),
        ),
        migrations.CreateModel(
            name='TechnicalAssessmentAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('question_count', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(10), django.core.validators.MaxValueValidator(30)])),
                ('timed', models.BooleanField(default=True)),
                ('duration_seconds', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('status', models.CharField(choices=[('in_progress', 'In progress'), ('submitted', 'Submitted'), ('expired', 'Expired')], default='in_progress', max_length=12)),
                ('correct_count', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('score_percent', models.PositiveSmallIntegerField(blank=True, null=True, validators=[django.core.validators.MaxValueValidator(100)])),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('company', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='assessment_attempts', to='portal.companypreparation')),
                ('subject', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='assessment_attempts', to='portal.coresubject')),
                ('topic', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='assessment_attempts', to='portal.coretopic')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='technical_assessment_attempts', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-started_at']},
        ),
        migrations.AddConstraint(
            model_name='technicalassessmentattempt',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('company__isnull', True), ('subject__isnull', False), ('topic__isnull', True)), models.Q(('company__isnull', True), ('subject__isnull', True), ('topic__isnull', False)), models.Q(('company__isnull', False), ('subject__isnull', True), ('topic__isnull', True)), _connector='OR'), name='technical_assessment_single_scope'),
        ),
        migrations.AddConstraint(
            model_name='technicalassessmentattempt',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('duration_seconds__isnull', False), ('timed', True)), models.Q(('duration_seconds__isnull', True), ('timed', False)), _connector='OR'), name='technical_assessment_timer_matches_mode'),
        ),
        migrations.CreateModel(
            name='TechnicalAssessmentQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order', models.PositiveSmallIntegerField()),
                ('prompt', models.TextField()),
                ('options', models.JSONField()),
                ('correct_option', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(3)])),
                ('explanation', models.TextField()),
                ('topic_title', models.CharField(max_length=160)),
                ('difficulty', models.CharField(choices=[('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')], max_length=10)),
                ('selected_option', models.PositiveSmallIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(3)])),
                ('marked_for_review', models.BooleanField(default=False)),
                ('was_correct', models.BooleanField(blank=True, null=True)),
                ('attempt', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='questions', to='portal.technicalassessmentattempt')),
                ('question', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='attempts', to='portal.corequestion')),
            ],
            options={'ordering': ['order']},
        ),
        migrations.AddConstraint(
            model_name='technicalassessmentquestion',
            constraint=models.UniqueConstraint(fields=('attempt', 'order'), name='unique_technical_assessment_order'),
        ),
        migrations.AddConstraint(
            model_name='technicalassessmentquestion',
            constraint=models.UniqueConstraint(fields=('attempt', 'question'), name='unique_technical_assessment_question'),
        ),
        migrations.RunPython(seed_part3, migrations.RunPython.noop),
    ]
