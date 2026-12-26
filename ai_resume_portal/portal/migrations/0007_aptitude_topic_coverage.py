from django.db import migrations


QUESTIONS = [
    ('quantitative', 'Profit and Loss', 'An item is sold for $540 at a profit of 20%. What was its cost price?', ['$432', '$450', '$480', '$648'], 1, 'A 20% profit means the selling price is 120% of cost. The cost is $540 ÷ 1.2 = $450.'),
    ('quantitative', 'Discount', 'A $1,200 item is discounted by 15%. What is its sale price?', ['$180', '$1,020', '$1,040', '$1,080'], 1, 'The discount is 0.15 × $1,200 = $180. The sale price is $1,200 − $180 = $1,020.'),
    ('quantitative', 'Ratio and Proportion', 'The ratio of apples to oranges is 4:7. If there are 88 fruits, how many are apples?', ['24', '28', '32', '56'], 2, 'The ratio has 11 parts; each part is 88 ÷ 11 = 8. Apples account for 4 × 8 = 32.'),
    ('quantitative', 'Time and Work', 'Eight workers finish a job in 15 days. At the same rate, how many days would 12 workers take?', ['8', '10', '12', '22.5'], 1, 'The work is 8 × 15 = 120 worker-days. With 12 workers, it takes 120 ÷ 12 = 10 days.'),
    ('quantitative', 'Compound Interest', 'What is the compound interest on $2,000 at 10% per year for 2 years, compounded annually?', ['$200', '$400', '$420', '$2,420'], 2, 'The amount is $2,000 × 1.1² = $2,420, so the compound interest is $2,420 − $2,000 = $420.'),
    ('quantitative', 'Average', 'What is the average of 5, 7, 9, and 11?', ['7', '8', '9', '32'], 1, 'The sum is 32 and there are 4 values, so the average is 32 ÷ 4 = 8.'),
    ('quantitative', 'Number System', 'What is the least positive number divisible by 6, 8, and 15?', ['60', '90', '120', '240'], 2, 'The least common multiple is 2³ × 3 × 5 = 120.'),
    ('logical', 'Coding-Decoding', 'In a code, each letter is replaced by the letter two places later (CAT → ECV). How is DOG written?', ['FQI', 'EPH', 'FQH', 'DPI'], 0, 'Shift each letter forward by two places: D→F, O→Q, G→I, giving FQI.'),
    ('logical', 'Blood Relations', 'Maya is the mother of Ravi. Ravi is the brother of Leena. How is Maya related to Leena?', ['Aunt', 'Sister', 'Mother', 'Grandmother'], 2, 'Ravi and Leena are siblings, so their mother Maya is also Leena’s mother.'),
    ('logical', 'Syllogisms', 'All analysts are detail-oriented. Some detail-oriented people are designers. Which conclusion must follow?', ['All analysts are designers.', 'Some analysts are designers.', 'No analysts are designers.', 'No definite conclusion about analysts being designers follows.'], 3, 'The designers may or may not be analysts; the premises do not establish an overlap between those groups.'),
    ('logical', 'Seating Arrangements', 'Four people sit in a row facing north. S is immediately left of P, P is immediately left of Q, and Q is immediately left of R. Who is second from the left?', ['S', 'P', 'Q', 'R'], 1, 'The order is S, P, Q, R, so P is second from the left.'),
    ('logical', 'Puzzles', 'Three boxes are labeled Apples, Oranges, and Mixed. Every label is wrong. From which box should you draw one fruit first to identify all three boxes?', ['The box labeled Apples', 'The box labeled Oranges', 'The box labeled Mixed', 'Any box; the labels give no information'], 2, 'The box labeled Mixed cannot be mixed because its label is wrong. Drawing one fruit identifies its single-fruit contents, then the two remaining incorrect labels determine the other boxes.'),
    ('verbal', 'Grammar', 'Choose the grammatically correct sentence.', ['Neither the manager nor the assistants was available.', 'Neither the manager nor the assistants were available.', 'Neither the manager or the assistants were available.', 'Neither the manager nor the assistants is available yesterday.'], 1, 'With “neither … nor,” the verb agrees with the nearer subject. “Assistants” is plural, so “were” is correct.'),
    ('verbal', 'Synonyms and Antonyms', 'Which word is an antonym of “rigid” in the sense of not easily bent or changed?', ['Stiff', 'Flexible', 'Strict', 'Fixed'], 1, '“Flexible” means able to bend or change readily and is the opposite of “rigid.”'),
    ('verbal', 'Sentence Correction', 'Choose the corrected sentence: “The list of candidates are on the desk.”', ['The list of candidates are on the desk.', 'The list of candidates is on the desk.', 'The lists of candidate is on the desk.', 'The list of candidates were on the desk.'], 1, 'The subject is singular “list,” so it takes the singular verb “is.”'),
]


def seed_topic_questions(apps, schema_editor):
    Question = apps.get_model('portal', 'AptitudeQuestion')
    for category, topic, prompt, options, correct_option, explanation in QUESTIONS:
        Question.objects.get_or_create(
            prompt=prompt,
            defaults={
                'category': category,
                'topic': topic,
                'options': options,
                'correct_option': correct_option,
                'explanation': explanation,
                'difficulty': 'intermediate',
                'is_active': True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0006_aptitude_module'),
    ]

    operations = [
        migrations.RunPython(seed_topic_questions, migrations.RunPython.noop),
    ]
