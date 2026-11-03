from rest_framework import serializers
from .models import Question, Tag, Option, QuestionTag, User, Course


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ['text', 'is_correct']


class QuestionSerializer(serializers.ModelSerializer):
    options = OptionSerializer(many=True)
    tags = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )
    course = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )

    class Meta:
        model = Question
        fields = ['id', 'text', 'difficulty', 'question_type', 'options', 'tags', 'course']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['tags'] = [qt.tag.name for qt in instance.question_tags.all()]
        data['course'] = instance.course.name if instance.course else None
        data['created_by'] = instance.created_by.username if instance.created_by else None
        return data

    def validate(self, data):
        options = data.get('options', [])
        question_type = data.get('question_type', 'mcq')

        if len(options) < 2:
            raise serializers.ValidationError(
                'Μια ερώτηση χρειάζεται τουλάχιστον 2 επιλογές.'
            )
        if question_type == 'true_false' and len(options) != 2:
            raise serializers.ValidationError(
                'Ερώτηση σωστού/λάθους πρέπει να έχει ακριβώς 2 επιλογές.'
            )
        correct_count = sum(1 for opt in options if opt.get('is_correct'))
        if correct_count != 1:
            raise serializers.ValidationError(
                'Πρέπει να υπάρχει ακριβώς μία σωστή επιλογή.'
            )
        return data

    def create(self, validated_data):
        options_data = validated_data.pop('options')
        tags_data = validated_data.pop('tags', [])
        course_name = validated_data.pop('course', None)

        course = None
        if course_name:
            course, _ = Course.objects.get_or_create(name=course_name)

        question = Question.objects.create(course=course, **validated_data)

        for option in options_data:
            Option.objects.create(question=question, **option)
        for tag_name in tags_data:
            tag, _ = Tag.objects.get_or_create(name=tag_name)
            QuestionTag.objects.create(question=question, tag=tag)

        return question

    def update(self, instance, validated_data):
        options_data = validated_data.pop('options', None)
        tags_data = validated_data.pop('tags', None)
        course_name = validated_data.pop('course', None)

        instance.text = validated_data.get('text', instance.text)
        instance.difficulty = validated_data.get('difficulty', instance.difficulty)
        instance.question_type = validated_data.get('question_type', instance.question_type)

        if course_name:
            course, _ = Course.objects.get_or_create(name=course_name)
            instance.course = course

        instance.save()

        if options_data is not None:
            instance.options.all().delete()
            for option in options_data:
                Option.objects.create(question=instance, **option)

        if tags_data is not None:
            instance.question_tags.all().delete()
            for tag_name in tags_data:
                tag, _ = Tag.objects.get_or_create(name=tag_name)
                QuestionTag.objects.create(question=instance, tag=tag)

        return instance
    
class RegisterSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'role']

    def create(self, validated_data):

        password = validated_data.pop('password')

        user = User(**validated_data)

        user.set_password(password)

        user.save()

        return user
    
class StudentOptionSerializer(serializers.ModelSerializer):
    """Επιλογή όπως τη βλέπει ο ΜΑΘΗΤΗΣ: χωρίς το is_correct."""
    class Meta:
        model = Option
        fields = ['id', 'text']


class StudentQuestionSerializer(serializers.ModelSerializer):
    """Ερώτηση όπως τη βλέπει ο μαθητής: χωρίς σωστές απαντήσεις, χωρίς δυσκολία."""
    options = StudentOptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'question_type', 'options']
