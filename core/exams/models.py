from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import MinValueValidator, MaxValueValidator

class User(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    )

    username = models.CharField(max_length=50, unique=True)

    email = models.EmailField(unique=True)

    password = models.CharField(max_length=255)

    role = models.CharField(
            max_length=20,
            choices=ROLE_CHOICES
        )

    created_at = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
            self.password = make_password(raw_password)

    def check_password(self, raw_password):
            return check_password(raw_password, self.password)

    def __str__(self):
            return self.username
    
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False


class Course(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Question(models.Model):
    QUESTION_TYPE_CHOICES = (
        ('mcq', 'Multiple Choice'),
        ('true_false', 'True/False'),
    )

    text = models.TextField()

    course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
    )

    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPE_CHOICES,
        default='mcq',
    )

    difficulty = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    image_url = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.text[:50]

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)


class QuestionTag(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='question_tags'
    )
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)


class Option(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options'
    )
    text = models.TextField()
    is_correct = models.BooleanField(default=False)

class Test(models.Model):
    DIFFICULTY_LEVEL_CHOICES = (
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    )
    TEST_TYPE_CHOICES = (
        ('manual', 'Δημιουργημένο από καθηγητή'),
        ('auto', 'Αυτόματη παραγωγή'),
    )

    title = models.CharField(max_length=100)

    test_type = models.CharField(
        max_length=10,
        choices=TEST_TYPE_CHOICES,
        default='auto',
    )

    instructor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tests',
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tests',
    )

    difficulty_level = models.CharField(
        max_length=10,
        choices=DIFFICULTY_LEVEL_CHOICES,
        null=True,
        blank=True,
    )

    target_difficulty = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    total_questions = models.IntegerField(default=10)

    minutes_per_question = models.FloatField(
        default=2,
        validators=[MinValueValidator(0.5)]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.difficulty_level})"
    def total_time_minutes(self):
        return self.total_questions * self.minutes_per_question
    


class TestQuestion(models.Model):
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='test_questions',
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='test_questions',
    )

    position = models.IntegerField()

    class Meta:
        ordering = ['position']
        unique_together = ('test', 'question')

    def __str__(self):
        return f"{self.test.title} - θέση {self.position}"
    
class Attempt(models.Model):
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='attempts',
    )
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='attempts',
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username} - {self.test.title}"
    
class Answer(models.Model):
    attempt = models.ForeignKey(
        Attempt,
        on_delete=models.CASCADE,
        related_name='answers',
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='answers',
    )
    selected_option = models.ForeignKey(
        Option,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='answers',
    )
    response_time = models.FloatField(null=True, blank=True)
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = ('attempt', 'question')

    def __str__(self):
        return f"{self.attempt} - ερώτηση {self.question_id}"
    
class Result(models.Model):
    attempt = models.OneToOneField(
        Attempt,
        on_delete=models.CASCADE,
        related_name='result',
    )
    score = models.FloatField(null=True, blank=True)
    standard_error = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"{self.attempt} - βαθμός: {self.score}"
    
class QuestionStatistics(models.Model):
    question = models.OneToOneField(
        Question,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='statistics',
    )
    total_answers = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    difficulty_index = models.FloatField(null=True, blank=True)
    discrimination_index = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"Στατιστικά ερώτησης {self.question_id}"