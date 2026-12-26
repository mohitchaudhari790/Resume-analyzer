from django.db import migrations


CONTENT = [
    {
        'slug': 'dbms-query-design',
        'subject': 'dbms',
        'title': 'Joins, Aggregation, and Query Design',
        'explanation': 'Relational queries combine rows using joins and summarize groups with aggregate functions. Query design starts from the desired result, then applies joins, filters, grouping, and ordering while accounting for NULL values and duplicate rows.',
        'example': 'To count orders per customer, join Customers to Orders on customer_id, group by customer_id, and use COUNT(order_id). A LEFT JOIN keeps customers who have no orders.',
        'revision': 'Review join cardinality, inner versus outer joins, COUNT(*) versus COUNT(column), NULL behavior, grouping, and query plans.',
        'interview': [
            {'question': 'When would you use a LEFT JOIN?', 'answer': 'When all rows from the left relation must remain in the result, including rows with no matching right-side record.'},
            {'question': 'Why can a join produce more rows than either input?', 'answer': 'A key may match multiple rows on the other side, creating one output row per matching pair.'},
        ],
        'questions': [
            ('Which join keeps every row from its left input?', 'LEFT JOIN', 'INNER JOIN', 'CROSS JOIN', 'SELF JOIN', 'LEFT JOIN preserves left-side rows and fills unmatched right-side columns with NULL.', 'easy'),
            ('Which clause filters groups after aggregation?', 'HAVING', 'WHERE', 'ORDER BY', 'FROM', 'HAVING applies conditions to grouped results; WHERE filters input rows.', 'easy'),
            ('What does COUNT(column_name) exclude?', 'Rows where that column is NULL', 'Rows where that column is zero', 'Rows with duplicate values only', 'Every row after a join', 'COUNT(expression) counts non-NULL expression values.', 'easy'),
            ('What can a one-to-many join do to the number of result rows?', 'Repeat a left row once for each matching right row', 'Always reduce rows to one', 'Remove all unmatched left rows regardless of join type', 'Guarantee unique left-side keys', 'Each matching pair contributes a result row, so a left row can appear multiple times.', 'medium'),
            ('Why use an index on a frequently filtered column?', 'It may reduce the rows that must be scanned', 'It guarantees every query is constant time', 'It removes the need for constraints', 'It sorts stored table rows permanently', 'A suitable index can help locate matching rows, though plans and selectivity matter.', 'medium'),
            ('What is a common effect of applying WHERE before GROUP BY?', 'Rows not matching the predicate do not contribute to aggregates', 'It filters only the final aggregate rows', 'It changes NULL into zero', 'It guarantees an index scan', 'WHERE restricts the rows entering grouping and aggregation.', 'medium'),
            ('Which query concept describes how the database intends to execute a statement?', 'Execution plan', 'Foreign key', 'View definition only', 'Transaction log', 'An execution plan describes operations such as scans, joins, and sorts.', 'medium'),
            ('What is a key risk when joining two tables on a non-unique attribute?', 'Unexpected row multiplication', 'Automatic transaction rollback', 'Loss of all NULL values', 'A guaranteed syntax error', 'Multiple matches on either side can multiply combinations in the output.', 'hard'),
            ('Which statement about a B-tree index is generally true?', 'It can support ordered lookups and range scans', 'It always improves every write and read', 'It stores only NULL values', 'It replaces the table data in every database', 'B-tree ordering can support equality, range, and ordered access patterns.', 'hard'),
            ('Why should query performance be checked with representative data?', 'Selectivity and data distribution affect the chosen plan and runtime', 'SQL syntax changes with row count', 'Indexes stop enforcing uniqueness on large tables', 'Transactions are disabled for large tables', 'Data volume and distribution can change estimates and the most efficient plan.', 'hard'),
        ],
    },
    {
        'slug': 'operating-systems-concurrency',
        'subject': 'operating-systems',
        'title': 'Concurrency and Process Coordination',
        'explanation': 'Concurrent programs make progress through overlapping execution. Shared state must be coordinated so interleavings do not violate invariants; synchronization should also avoid deadlock and starvation.',
        'example': 'A producer-consumer queue can guard its shared buffer with a mutex and use condition variables to sleep while empty or full rather than repeatedly polling.',
        'revision': 'Review critical sections, atomicity, mutexes, semaphores, condition variables, deadlock, starvation, and producer-consumer coordination.',
        'interview': [
            {'question': 'What is a critical section?', 'answer': 'A region that accesses shared state and requires coordination to preserve correctness.'},
            {'question': 'How can condition variables reduce busy waiting?', 'answer': 'They let a thread sleep until a predicate may have changed, then recheck it while holding the associated lock.'},
        ],
        'questions': [
            ('What is a race condition?', 'The result depends on the timing or interleaving of concurrent operations', 'A process always runs before its threads', 'A CPU cache is empty', 'A program contains only one thread', 'A race occurs when uncontrolled concurrent operations make behavior timing-dependent.', 'easy'),
            ('What is the primary purpose of a mutex?', 'Provide mutual exclusion for a protected critical section', 'Store files permanently', 'Choose the next network route', 'Allocate virtual addresses', 'A mutex allows one owner at a time to enter a protected region.', 'easy'),
            ('What does a counting semaphore represent?', 'A count of available instances of a resource', 'The number of CPU registers', 'A process identifier', 'A file-system path', 'A counting semaphore tracks permits for a bounded set of resources.', 'easy'),
            ('Why should a condition-variable wait usually be inside a loop?', 'The predicate can still be false after the thread wakes', 'A wake always terminates the process', 'A loop prevents context switches', 'Condition variables store the protected data', 'Spurious wakeups or competing threads mean the predicate must be checked again.', 'medium'),
            ('Which situation is a deadlock?', 'Each of two processes waits indefinitely for a resource held by the other', 'A process voluntarily sleeps for a timer', 'A thread finishes its work', 'A scheduler switches between ready processes', 'Circular waiting for held resources can prevent all involved processes from progressing.', 'medium'),
            ('What is starvation in scheduling or locking?', 'A task waits indefinitely because others repeatedly receive service', 'A task uses no memory', 'Every task completes in a fixed order', 'A process owns no resources', 'Starvation is unbounded postponement despite continued system activity.', 'medium'),
            ('What does an atomic operation guarantee?', 'It appears indivisible with respect to the relevant concurrent observers', 'It is always faster than a normal operation', 'It persists through a power failure', 'It can never fail', 'Atomicity prevents observers from seeing a partial operation, subject to the operation’s contract.', 'medium'),
            ('Why can lock ordering prevent a class of deadlocks?', 'A consistent acquisition order prevents circular wait', 'It removes the need to release locks', 'It makes every operation lock-free', 'It prevents all scheduling delays', 'A global order avoids cycles in resource acquisition dependencies.', 'hard'),
            ('What is the benefit of a bounded producer-consumer buffer?', 'It limits queued work and provides backpressure', 'It guarantees consumers never wait', 'It removes the need for synchronization', 'It stores unlimited items at fixed memory cost', 'A finite capacity bounds memory and can make producers wait when consumers fall behind.', 'hard'),
            ('What is a potential drawback of a spinlock?', 'It can waste CPU while waiting for a lock', 'It cannot protect shared data', 'It always causes a deadlock', 'It requires a disk write for each lock', 'Spinning consumes execution time while the lock remains unavailable.', 'hard'),
        ],
    },
    {
        'slug': 'computer-networks-web-services',
        'subject': 'computer-networks',
        'title': 'Routing, HTTP, and Reliable Services',
        'explanation': 'Network applications build on routing and transport behavior. Web systems use HTTP semantics, name resolution, secure transport, and explicit handling of retries, timeouts, and failures.',
        'example': 'A client can resolve a host through DNS, establish a TLS-protected connection, send an HTTP request, and enforce a timeout while awaiting the response.',
        'revision': 'Review routing versus switching, HTTP methods and status codes, TLS, DNS caching, idempotency, retries, and timeout budgets.',
        'interview': [
            {'question': 'Why should clients set request timeouts?', 'answer': 'To bound resource usage and avoid waiting indefinitely when a dependency is slow or unreachable.'},
            {'question': 'Why are retries safest for idempotent operations?', 'answer': 'Repeating an idempotent request has the same intended effect as performing it once.'},
        ],
        'questions': [
            ('What does a router primarily use to forward packets between networks?', 'Network-layer addressing and routing information', 'Application window titles', 'Database primary keys', 'File names', 'Routers forward packets using network-layer destinations and routing tables.', 'easy'),
            ('Which HTTP method is conventionally used to retrieve a representation?', 'GET', 'DELETE', 'CONNECT', 'TRACE only', 'GET requests a representation of a resource.', 'easy'),
            ('What does HTTP status code 404 commonly indicate?', 'The requested resource was not found', 'The request succeeded with a body', 'The server moved permanently', 'The client is authenticated', '404 indicates that the server did not find a current representation for the target resource.', 'easy'),
            ('What does TLS provide for a correctly validated connection?', 'Confidentiality and integrity in transit, with peer authentication', 'Guaranteed application correctness', 'Protection from all endpoint malware', 'Reliable delivery without a transport protocol', 'TLS protects a channel and authenticates the peer when certificate validation succeeds.', 'medium'),
            ('Why can DNS caching improve performance?', 'It can avoid repeating some name-resolution work', 'It encrypts every HTTP response', 'It guarantees an address never changes', 'It replaces routing tables', 'Cached records can reduce repeated lookup latency until their TTL or cache policy expires.', 'medium'),
            ('What property makes an operation idempotent?', 'Repeating it has the same intended effect as performing it once', 'It always returns identical bytes', 'It never uses a network', 'It cannot produce an error', 'Idempotence concerns effect, not necessarily identical response content.', 'medium'),
            ('Why use exponential backoff with jitter for retries?', 'To reduce synchronized retry bursts and spread load', 'To guarantee every retry succeeds', 'To avoid setting timeouts', 'To make requests non-idempotent', 'Backoff and jitter reduce retry storms when many clients encounter the same failure.', 'medium'),
            ('What does a TCP acknowledgment generally communicate?', 'Receipt of bytes up to an acknowledged sequence point', 'Successful execution of an HTTP handler', 'A DNS record expiration', 'That the remote application committed a transaction', 'TCP acknowledgments concern transport-level sequence space, not application processing.', 'hard'),
            ('What is a consequence of an overly long client timeout?', 'Resources may remain occupied while a dependency is unhealthy', 'The request becomes idempotent', 'TLS is disabled', 'The server cannot return an error', 'Long waits can tie up threads, connections, or other resources during failure.', 'hard'),
            ('What is a common reason for using a circuit breaker?', 'Stop repeatedly calling a failing dependency for a period', 'Guarantee zero network latency', 'Replace authentication', 'Compress every request', 'A circuit breaker limits repeated calls to an unhealthy dependency and may allow later probes.', 'hard'),
        ],
    },
    {
        'slug': 'object-oriented-design-principles',
        'subject': 'object-oriented-programming',
        'title': 'Interfaces, Substitutability, and Design',
        'explanation': 'Good object-oriented design exposes stable contracts and separates responsibilities. Abstractions let clients rely on behavior while implementations vary, and dependency direction can be managed through interfaces.',
        'example': 'A notification service can depend on a Sender interface; email and SMS implementations can be substituted in tests or production without changing the service workflow.',
        'revision': 'Review interfaces, substitutability, dependency inversion, cohesion, coupling, composition, and behavior-preserving overrides.',
        'interview': [
            {'question': 'What is dependency inversion?', 'answer': 'High-level policy and low-level details depend on abstractions rather than directly on one another.'},
            {'question': 'Why is substitutability more than matching method signatures?', 'answer': 'An implementation must honor the behavioral expectations and invariants of the abstraction.'},
        ],
        'questions': [
            ('What is an interface primarily used to express?', 'A contract of operations available to clients', 'The exact memory layout of every implementation', 'A database backup', 'The order of source files', 'An interface describes a usable contract while leaving implementation details separate.', 'easy'),
            ('What does high cohesion generally mean?', 'A module’s responsibilities are closely related', 'Every module depends on every other module', 'A module has no tests', 'All methods are static', 'High cohesion keeps a component focused on related responsibilities.', 'easy'),
            ('What does loose coupling generally improve?', 'The ability to change one component with fewer effects on others', 'The number of required global variables', 'The need for explicit contracts', 'The size of every object', 'Lower dependency strength reduces ripple effects when implementation details change.', 'easy'),
            ('What does the Dependency Inversion Principle recommend?', 'Depend on abstractions rather than concrete details', 'Place every class in one file', 'Avoid interfaces in all systems', 'Make high-level policy depend on low-level database classes', 'The principle separates policy from details through stable abstractions.', 'medium'),
            ('What can violate substitutability in an override?', 'Strengthening preconditions callers must satisfy', 'Preserving the base behavior contract', 'Returning a valid subtype result', 'Using a private helper method', 'A subtype that requires more than the base contract breaks callers that were valid for the base type.', 'medium'),
            ('When is composition often preferable to inheritance?', 'When behavior can be assembled from collaborators without a true subtype relationship', 'Whenever two classes have any shared field', 'When no behavior should be reused', 'Only when classes are immutable', 'Composition avoids encoding reuse as an incorrect is-a relationship.', 'medium'),
            ('What is a practical benefit of injecting a dependency?', 'The caller can choose an implementation and tests can supply a controlled substitute', 'The dependency becomes impossible to change', 'Every object becomes globally shared', 'The program needs no configuration', 'Injection makes dependencies explicit and replaceable at the construction boundary.', 'medium'),
            ('What does interface segregation discourage?', 'Forcing clients to depend on methods they do not use', 'Using focused interfaces', 'Testing through contracts', 'Separating unrelated responsibilities', 'Smaller client-specific contracts avoid unnecessary dependencies on unrelated operations.', 'hard'),
            ('What is a likely risk of a deep inheritance hierarchy?', 'Behavior and coupling become harder to understand and safely change', 'Objects stop having methods', 'Composition becomes impossible', 'Every call becomes compile-time only', 'Deep hierarchies can make behavior depend on many inherited layers and overrides.', 'hard'),
            ('Why should an abstraction remain stable while implementations vary?', 'Clients can rely on a consistent contract despite implementation changes', 'It prevents all defects', 'It guarantees constant-time execution', 'It removes the need for documentation', 'A stable contract limits the changes clients need when an implementation changes.', 'hard'),
        ],
    },
    {
        'slug': 'data-structures-algorithms-patterns',
        'subject': 'data-structures-algorithms',
        'title': 'Hashing, Trees, and Algorithm Patterns',
        'explanation': 'Hash tables, trees, and standard algorithm patterns organize work around useful invariants. Choosing a structure depends on the operations, ordering requirements, expected input, and worst-case behavior.',
        'example': 'A hash set can detect duplicates in expected linear time by inserting each value and checking whether it already exists.',
        'revision': 'Review hash collisions, balanced trees, traversals, BFS/DFS, two pointers, sliding windows, and complexity bounds.',
        'interview': [
            {'question': 'What is a hash collision?', 'answer': 'Two distinct keys map to the same hash-table location or bucket.'},
            {'question': 'When is a sliding window useful?', 'answer': 'For contiguous ranges where a maintained window can be expanded or contracted efficiently.'},
        ],
        'questions': [
            ('What is a hash collision?', 'Different keys map to the same bucket or table index', 'A tree has two roots', 'A sorted array contains duplicates', 'A queue becomes empty', 'A collision occurs when distinct keys share a hash location and must be resolved.', 'easy'),
            ('Which structure is commonly used for breadth-first search?', 'Queue', 'Stack only', 'Sorted array only', 'Hash function only', 'A queue processes discovered vertices in first-in-first-out order by level.', 'easy'),
            ('What does an in-order traversal of a binary search tree produce?', 'Keys in nondecreasing order when the BST invariant holds', 'Keys in insertion order always', 'Only leaf values', 'A breadth-first ordering', 'Left-root-right traversal yields sorted keys under the BST ordering invariant.', 'easy'),
            ('What is the expected lookup time for a well-distributed hash table?', 'O(1)', 'O(n log n)', 'O(n^2)', 'O(2^n)', 'With controlled load and a suitable hash function, expected lookup is constant time.', 'medium'),
            ('Why balance a search tree?', 'To keep its height and operations near logarithmic', 'To guarantee that all values are equal', 'To remove ordering', 'To make traversal impossible', 'Balancing limits height so search, insertion, and deletion avoid a long chain.', 'medium'),
            ('When is a two-pointer approach often useful?', 'When scanning a sequence with relationships between positions or sorted values', 'Only for graph coloring', 'Only when input is encrypted', 'When no ordering or sequence exists', 'Two pointers can reduce repeated scans for pair, partition, and window problems.', 'medium'),
            ('What is the space complexity of an adjacency list for a graph?', 'O(V + E)', 'O(V^2) in every case', 'O(1)', 'O(E^2)', 'An adjacency list stores vertices and their incident edge entries.', 'medium'),
            ('What is the worst-case search time in an unbalanced binary search tree?', 'O(n)', 'O(1)', 'O(log log n)', 'O(E log V)', 'A degenerate tree can have height proportional to the number of nodes.', 'hard'),
            ('Why can a sliding-window algorithm be linear even with nested loops?', 'Each pointer advances only a bounded number of times', 'Nested loops are always constant time', 'The input is sorted automatically', 'The algorithm never reads values', 'A monotone window can move each endpoint at most O(n) times overall.', 'hard'),
            ('What does a hash-table load factor measure?', 'The ratio of stored entries to the number of buckets or slots', 'The height of a balanced tree', 'The number of graph components', 'The average length of source code', 'Load factor describes occupancy and helps determine when resizing is useful.', 'hard'),
        ],
    },
    {
        'slug': 'software-engineering-quality',
        'subject': 'software-engineering',
        'title': 'Architecture, Reliability, and Quality',
        'explanation': 'Software architecture makes system-wide trade-offs explicit. Reliability depends on clear boundaries, failure handling, testing, observability, and operational feedback as well as clean code.',
        'example': 'A service can isolate a slow external API behind a client with timeouts, bounded retries, metrics, and a fallback that reports unavailable data rather than inventing a successful result.',
        'revision': 'Review quality attributes, separation of concerns, test levels, observability, failure isolation, and deployment feedback.',
        'interview': [
            {'question': 'What is observability?', 'answer': 'The ability to infer internal system state from outputs such as logs, metrics, and traces.'},
            {'question': 'Why use layered testing?', 'answer': 'Different test levels balance feedback speed, isolation, and confidence across component boundaries.'},
        ],
        'questions': [
            ('What is a functional requirement?', 'A behavior or capability the system must provide', 'A maximum response-time target only', 'A code-formatting rule', 'A hardware purchase order', 'Functional requirements describe system behavior or services.', 'easy'),
            ('What does a unit test primarily verify?', 'A small unit of behavior in isolation', 'Every production dependency at once', 'The entire user journey only', 'A deployment region', 'Unit tests focus on small units and generally isolate collaborators.', 'easy'),
            ('What is observability commonly built from?', 'Logs, metrics, and traces', 'Only source comments', 'Only database indexes', 'Color themes and icons', 'These signals expose events, aggregate behavior, and request paths through a system.', 'easy'),
            ('What is a non-functional requirement?', 'A measurable quality constraint such as latency or availability', 'A button click behavior only', 'A class name', 'An implementation commit', 'Non-functional requirements describe system qualities or constraints.', 'medium'),
            ('Why use a timeout when calling an external dependency?', 'Bound waiting and protect local resources from indefinite stalls', 'Guarantee the dependency is correct', 'Avoid reporting failures', 'Make all retries safe', 'Timeouts limit resource occupation when a remote service is slow or unavailable.', 'medium'),
            ('What does a canary deployment do?', 'Exposes a change to a small portion of traffic before wider rollout', 'Deletes the previous release before testing', 'Disables monitoring', 'Runs only unit tests on a developer laptop', 'A canary limits exposure while operators evaluate the change.', 'medium'),
            ('What is the purpose of an integration test?', 'Verify behavior across collaborating components or boundaries', 'Measure only source formatting', 'Replace every unit test', 'Guarantee no production incidents', 'Integration tests exercise interactions that isolated unit tests do not cover.', 'medium'),
            ('Why should retries be bounded?', 'Unbounded retries can amplify load and delay failure handling', 'Retries always corrupt data', 'A bounded retry guarantees availability', 'Timeouts do not work with retries', 'Retry limits and backoff help prevent cascading overload during dependency failures.', 'hard'),
            ('What does a service-level objective represent?', 'A target for a service reliability or performance indicator over a period', 'A guaranteed absence of all incidents', 'A specific source-code style', 'A database normalization form', 'An SLO defines a measurable target for service behavior.', 'hard'),
            ('Why separate deployment from release with a feature flag?', 'A change can be deployed while its user-facing behavior is controlled separately', 'The code no longer needs tests', 'The feature flag automatically rolls back data', 'It removes configuration', 'Feature flags can control exposure after code is deployed, though they require lifecycle management.', 'hard'),
        ],
    },
    {
        'slug': 'computer-architecture-performance',
        'subject': 'computer-architecture',
        'title': 'Pipelines, Caches, and Performance',
        'explanation': 'Processors exploit instruction-level parallelism and memory hierarchies to improve throughput. Performance depends on dependencies, cache behavior, branching, and the balance between latency and throughput.',
        'example': 'A loop that walks a contiguous array often uses cache lines effectively, while pointer-chasing through scattered nodes can trigger more cache misses.',
        'revision': 'Review pipeline hazards, branch prediction, cache locality, cache lines, virtual memory translation, and latency versus throughput.',
        'interview': [
            {'question': 'What is temporal locality?', 'answer': 'The tendency for recently accessed data or instructions to be accessed again soon.'},
            {'question': 'How does a pipeline hazard affect execution?', 'answer': 'It can prevent an instruction from proceeding at the intended stage or cycle until a dependency or resource issue is resolved.'},
        ],
        'questions': [
            ('What is a cache hit?', 'The requested data is found in the cache', 'The CPU cannot decode an instruction', 'A disk is full', 'A branch target is invalid', 'A cache hit avoids fetching that data from a lower level of the memory hierarchy.', 'easy'),
            ('What does temporal locality describe?', 'Recently used data is likely to be used again soon', 'Adjacent addresses are always unused', 'Programs never repeat instructions', 'Memory latency is constant', 'Temporal locality is reuse of the same or nearby-in-time data.', 'easy'),
            ('What does a CPU pipeline aim to improve?', 'Instruction throughput by overlapping execution stages', 'Disk capacity', 'Source-code readability only', 'Network packet delivery', 'Pipelining overlaps stages for multiple instructions when dependencies permit.', 'easy'),
            ('What is a data hazard?', 'An instruction depends on a result that is not yet available', 'Two files have the same name', 'A cache has no replacement policy', 'A clock has no frequency', 'A dependency can require forwarding, stalling, or reordering to preserve correctness.', 'medium'),
            ('Why can a branch misprediction reduce performance?', 'Speculatively executed work may need to be discarded and the pipeline refilled', 'It changes the program’s source text', 'It disables memory protection', 'It guarantees a cache hit', 'A wrong prediction wastes work and incurs a control-flow recovery cost.', 'medium'),
            ('What is spatial locality?', 'Nearby memory locations are likely to be accessed close together in time', 'A process has multiple threads', 'Every cache line contains one byte', 'A program uses no loops', 'Spatial locality helps cache lines serve accesses to nearby addresses.', 'medium'),
            ('What is a cache line?', 'A fixed-size block transferred between cache levels', 'A CPU scheduling queue', 'A type of source-code comment', 'A database row constraint', 'Caches transfer data in blocks called cache lines.', 'medium'),
            ('What is a common effect of pointer-heavy, scattered data structures?', 'Poor cache locality can increase memory stalls', 'Guaranteed constant-time traversal', 'Automatic vectorization in all cases', 'Elimination of page tables', 'Irregular accesses can defeat prefetching and lead to more cache misses.', 'hard'),
            ('How does a TLB help address translation?', 'It caches recent virtual-to-physical address translations', 'It stores application files', 'It predicts branch outcomes', 'It replaces CPU registers', 'A TLB avoids repeated page-table walks for recent translations.', 'hard'),
            ('What does throughput measure?', 'The amount of work completed per unit time', 'The delay for one request only', 'The size of a cache line', 'The number of source files', 'Throughput is a rate; latency describes elapsed time for an individual operation.', 'hard'),
        ],
    },
]


def add_content(apps, schema_editor):
    Subject = apps.get_model('portal', 'CoreSubject')
    Topic = apps.get_model('portal', 'CoreTopic')
    Question = apps.get_model('portal', 'CoreQuestion')
    for order, entry in enumerate(CONTENT, start=3):
        subject = Subject.objects.get(slug=entry['subject'])
        topic, _ = Topic.objects.get_or_create(
            slug=entry['slug'],
            defaults={
                'subject': subject,
                'title': entry['title'],
                'level': 'intermediate',
                'explanation': entry['explanation'],
                'practical_example': entry['example'],
                'revision_notes': entry['revision'],
                'interview_questions': entry['interview'],
                'display_order': order,
                'is_active': True,
            },
        )
        for prompt, correct, distractor_one, distractor_two, distractor_three, explanation, difficulty in entry['questions']:
            Question.objects.get_or_create(
                topic=topic,
                company=None,
                prompt=prompt,
                defaults={
                    'options': [correct, distractor_one, distractor_two, distractor_three],
                    'correct_option': 0,
                    'explanation': explanation,
                    'difficulty': difficulty,
                    'source_label': 'Core CS practice question',
                    'is_active': True,
                },
            )


def remove_content(apps, schema_editor):
    Topic = apps.get_model('portal', 'CoreTopic')
    Question = apps.get_model('portal', 'CoreQuestion')
    for entry in CONTENT:
        topic = Topic.objects.filter(slug=entry['slug']).first()
        if topic:
            Question.objects.filter(topic=topic, company__isnull=True).delete()
            topic.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('portal', '0011_technical_preparation_part3'),
    ]

    operations = [
        migrations.RunPython(add_content, remove_content),
    ]
