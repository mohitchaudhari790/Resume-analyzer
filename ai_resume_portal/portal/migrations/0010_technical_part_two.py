import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


STARTERS = {
    'python': '# Read the problem, parse stdin, and print the required output.\n',
    'c': '#include <stdio.h>\nint main(void) {\n    /* Read stdin; print the required output. */\n    return 0;\n}\n',
    'cpp': '#include <iostream>\nint main() {\n    // Read stdin; print the required output.\n    return 0;\n}\n',
    'java': 'import java.util.*;\nclass Main {\n    public static void main(String[] args) {\n        // Read stdin; print the required output.\n    }\n}\n',
    'javascript': '// Read stdin; print the required output.\n',
    'sql': '-- Write a query for the stated data and return the requested result.\n',
    'php': '<?php\n// Read stdin; print the required output.\n',
    'csharp': '// Read stdin; print the required output.\n',
    'go': 'package main\n\nfunc main() {\n    // Read stdin; print the required output.\n}\n',
    'kotlin': 'fun main() {\n    // Read stdin; print the required output.\n}\n',
    'typescript': '// Read stdin; print the required output.\n',
}


PROBLEMS = [
    ('sum-array-values', 'Sum Array Values', 'arrays', 'easy',
     'Read n followed by n integers. Print their sum. The input values may be negative.',
     '5\n2 -1 4 0 3\n', '8\n',
     [{'input': '3\n1 2 3\n', 'expected': '6\n'}, {'input': '4\n-2 5 -1 0\n', 'expected': '2\n'}],
     'Accumulate values in one pass. What is the time and extra-space complexity?'),
    ('palindrome-string', 'Check a Palindrome', 'strings', 'easy',
     'Read one non-empty line. Print true when it reads the same forward and backward, otherwise print false. Compare characters exactly; spaces and letter case are significant.',
     'level\n', 'true\n',
     [{'input': 'level\n', 'expected': 'true\n'}, {'input': 'Career AI\n', 'expected': 'false\n'}],
     'Can two pointers compare the ends without allocating a reversed copy?'),
    ('binary-search-index', 'Binary Search Index', 'searching', 'medium',
     'Read n, then n integers sorted in non-decreasing order, then target. Print the index of target (zero-based), or -1 if absent. If repeated, any matching index is accepted.',
     '5\n1 3 5 7 9\n7\n', '3\n',
     [{'input': '5\n1 3 5 7 9\n7\n', 'expected': '3\n'}, {'input': '4\n2 4 6 8\n5\n', 'expected': '-1\n'}],
     'Maintain a search interval and explain why each comparison discards half the remaining values.'),
    ('sort-integers', 'Sort the Integers', 'sorting', 'easy',
     'Read n followed by n integers. Print them in ascending order separated by spaces. Print an empty line when n is zero.',
     '5\n4 1 3 1 -2\n', '-2 1 1 3 4\n',
     [{'input': '5\n4 1 3 1 -2\n', 'expected': '-2 1 1 3 4\n'}, {'input': '3\n9 0 2\n', 'expected': '0 2 9\n'}],
     'Choose a sorting algorithm and state its expected time and additional space.'),
    ('reverse-linked-list-values', 'Reverse a Linked List', 'linked-lists', 'medium',
     'Read n followed by n integers representing a singly linked list in order. Print the values in reversed order, separated by spaces. For n = 0, print an empty line.',
     '4\n1 2 3 4\n', '4 3 2 1\n',
     [{'input': '4\n1 2 3 4\n', 'expected': '4 3 2 1\n'}, {'input': '1\n8\n', 'expected': '8\n'}],
     'For a node-based implementation, which three references are updated during iterative reversal?'),
    ('balanced-brackets', 'Balanced Brackets', 'stacks', 'easy',
     'Read one line containing only (), [], and {}. Print true if every opener is closed by the correct type in last-in-first-out order; otherwise print false.',
     '([]{})\n', 'true\n',
     [{'input': '([]{})\n', 'expected': 'true\n'}, {'input': '([)]\n', 'expected': 'false\n'}],
     'Use a stack. What should happen when a closer arrives and the stack is empty?'),
    ('queue-operations', 'Queue Operations', 'queues', 'medium',
     'Read n, then n commands, one per line. Commands are "push x" or "pop". For every pop, print the removed front value. Inputs guarantee pop is only used on a non-empty queue.',
     '5\npush 4\npush 7\npop\npush 9\npop\n', '4\n7\n',
     [{'input': '5\npush 4\npush 7\npop\npush 9\npop\n', 'expected': '4\n7\n'}, {'input': '3\npush -2\npop\npush 5\n', 'expected': '-2\n'}],
     'Which queue operations should be constant time, and which concrete structure supports that?'),
    ('recursive-factorial', 'Factorial with Recursion', 'recursion', 'easy',
     'Read an integer n where 0 <= n <= 12. Print n factorial, with 0! = 1. Use a recursive function and a correct base case.',
     '5\n', '120\n',
     [{'input': '5\n', 'expected': '120\n'}, {'input': '0\n', 'expected': '1\n'}],
     'Identify the base case and explain why every recursive call reaches it.'),
    ('binary-tree-depth', 'Maximum Binary Tree Depth', 'trees', 'medium',
     'Read a binary tree in level-order form as space-separated integers, using -1 for a missing node. The first token is the root; print the maximum number of nodes on a root-to-leaf path. An empty tree is a single token -1 and has depth 0.',
     '1 2 3 4 -1 -1 5\n', '3\n',
     [{'input': '1 2 3 4 -1 -1 5\n', 'expected': '3\n'}, {'input': '-1\n', 'expected': '0\n'}],
     'Compare recursive depth with breadth-first level counting.'),
    ('graph-reachable-count', 'Count Reachable Nodes', 'graphs', 'medium',
     'Read n m start, followed by m undirected edges (u v), with vertices numbered 0 through n-1. Print the number of vertices reachable from start.',
     '5 3 0\n0 1\n1 2\n3 4\n', '3\n',
     [{'input': '5 3 0\n0 1\n1 2\n3 4\n', 'expected': '3\n'}, {'input': '3 0 2\n', 'expected': '1\n'}],
     'Use BFS or DFS and mark a node when it is added to the worklist.'),
    ('fibonacci-dynamic-programming', 'Fibonacci with Dynamic Programming', 'dynamic-programming', 'easy',
     'Read n where 0 <= n <= 90. Print the nth Fibonacci number, with F(0)=0 and F(1)=1. Use an iterative dynamic-programming solution.',
     '10\n', '55\n',
     [{'input': '10\n', 'expected': '55\n'}, {'input': '0\n', 'expected': '0\n'}],
     'Keep only the previous two values to reduce auxiliary space to O(1).'),
    ('longest-increasing-subsequence', 'Longest Increasing Subsequence', 'dynamic-programming', 'hard',
     'Read n followed by n integers. Print the length of the longest strictly increasing subsequence. n is at most 2000.',
     '8\n10 9 2 5 3 7 101 18\n', '4\n',
     [{'input': '8\n10 9 2 5 3 7 101 18\n', 'expected': '4\n'}, {'input': '5\n5 4 3 2 1\n', 'expected': '1\n'}],
     'For O(n log n), maintain minimal tail values and use binary search for each input number.'),
]


def seed_problems(apps, schema_editor):
    Problem = apps.get_model('portal', 'CodingProblem')
    for slug, title, category, difficulty, description, sample_input, sample_output, cases, hint in PROBLEMS:
        Problem.objects.get_or_create(
            slug=slug,
            defaults={
                'title': title,
                'category': category,
                'difficulty': difficulty,
                'description': description,
                'sample_input': sample_input,
                'sample_output': sample_output,
                'public_test_cases': cases,
                'starter_code': STARTERS,
                'hint': hint,
                'is_active': True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0009_technical_preparation'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='TechnicalCodeSnippet',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120)),
                ('language', models.CharField(max_length=20)),
                ('source_code', models.TextField(max_length=12000)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='technical_code_snippets', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-updated_at']},
        ),
        migrations.CreateModel(
            name='TechnicalCodeSubmission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('language', models.CharField(max_length=20)),
                ('source_code', models.TextField(max_length=12000)),
                ('status', models.CharField(max_length=120)),
                ('output', models.TextField(blank=True, max_length=12000)),
                ('runtime_seconds', models.CharField(blank=True, max_length=40)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('snippet', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='submissions', to='portal.technicalcodesnippet')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='technical_code_submissions', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='CodingProblem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(max_length=80, unique=True)),
                ('title', models.CharField(max_length=160)),
                ('category', models.CharField(choices=[('arrays', 'Arrays'), ('strings', 'Strings'), ('searching', 'Searching'), ('sorting', 'Sorting'), ('linked-lists', 'Linked Lists'), ('stacks', 'Stacks'), ('queues', 'Queues'), ('recursion', 'Recursion'), ('trees', 'Trees'), ('graphs', 'Graphs'), ('dynamic-programming', 'Dynamic Programming')], max_length=24)),
                ('difficulty', models.CharField(choices=[('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')], max_length=10)),
                ('description', models.TextField()),
                ('sample_input', models.TextField(blank=True)),
                ('sample_output', models.TextField(blank=True)),
                ('public_test_cases', models.JSONField(default=list)),
                ('starter_code', models.JSONField(blank=True, default=dict)),
                ('hint', models.TextField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={'ordering': ['difficulty', 'title']},
        ),
        migrations.CreateModel(
            name='CodingProblemBookmark',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('problem', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bookmarks', to='portal.codingproblem')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='coding_problem_bookmarks', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='codingproblembookmark',
            constraint=models.UniqueConstraint(fields=('user', 'problem'), name='unique_coding_problem_bookmark'),
        ),
        migrations.CreateModel(
            name='CodingProblemSubmission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('language', models.CharField(max_length=20)),
                ('source_code', models.TextField(max_length=12000)),
                ('status', models.CharField(max_length=120)),
                ('passed_count', models.PositiveSmallIntegerField(default=0)),
                ('total_count', models.PositiveSmallIntegerField(default=0)),
                ('feedback', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('problem', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='submissions', to='portal.codingproblem')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='coding_problem_submissions', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.RunPython(seed_problems, migrations.RunPython.noop),
    ]
