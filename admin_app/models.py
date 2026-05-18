from django.db import models
from auth_app.models import User


class Admin(models.Model):
    user_account = models.ForeignKey(User, on_delete=models.CASCADE, related_name="admins")
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=100)
    contact_number = models.CharField(max_length=15)
    address = models.TextField()
    department = models.CharField(max_length=100)

    region = models.CharField(max_length=100)
    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    barangay = models.CharField(max_length=100)
    street_address = models.TextField()

    profile_picture = models.BinaryField(blank=True, null=True)
    id_picture = models.BinaryField(blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} (Admin)"

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Admin"
        verbose_name_plural = "Admins"


class Staff(models.Model):
    SEX_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
    ]
    CIVIL_STATUS_CHOICES = [
        ("Single", "Single"),
        ("Married", "Married"),
        ("Widowed", "Widowed"),
        ("Divorced", "Divorced"),
    ]

    user_account = models.ForeignKey(User, on_delete=models.CASCADE, related_name="staff")
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=100)
    contact_number = models.CharField(max_length=15)
    place_of_birth = models.TextField()
    position = models.CharField(max_length=100)
    sex = models.CharField(max_length=10, choices=SEX_CHOICES)
    civil_status = models.CharField(max_length=10, choices=CIVIL_STATUS_CHOICES)
    educational_attainment = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    age = models.PositiveIntegerField()

    region = models.CharField(max_length=100)
    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    barangay = models.CharField(max_length=100)
    street_address = models.TextField()

    profile_picture = models.BinaryField(blank=True, null=True)
    id_picture = models.BinaryField(blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} (Staff)"

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Staff"
        verbose_name_plural = "Staff Members"


class Document(models.Model):
    CATEGORY_CHOICES = [
        ('research', 'Research'),
        ('memo', 'Memorandum'),
        ('report', 'Report'),
        ('others', 'Others'),
    ]

    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    description = models.TextField(blank=True)  # user-provided or AI summary
    is_public = models.BooleanField(default=True)
    
    full_text = models.TextField(blank=True)  # raw extracted content
    extracted_summary = models.TextField(blank=True)  # short AI summary
    public_impact = models.TextField(blank=True)  # LLM-based impact suggestion
    extracted_tables = models.JSONField(blank=True, null=True)  # optional

    # Metadata fields per category
    authors = models.CharField(max_length=255, blank=True)       # research
    date_issued = models.DateField(null=True, blank=True)        # memo/report
    department = models.CharField(max_length=255, blank=True)    # all categories
    keywords = models.TextField(blank=True)                      # research or AI

    download_count = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    is_archived = models.BooleanField(default=False)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Document"
        verbose_name_plural = "Documents"


class DocumentLog(models.Model):
    ACTION_CHOICES = [
        ("upload", "Uploaded"),
        ("edit", "Edited"),
        ("archive", "Archived"),
        ("delete", "Deleted"),
        ("download", "Downloaded"),
        ("view", "Viewed"),
    ]

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="logs")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="document_logs")
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField(blank=True, null=True)  # extra info (e.g. reason for archive)

    def __str__(self):
        return f"{self.document.title} - {self.action} by {self.user.email} at {self.timestamp}"

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Document Log"
        verbose_name_plural = "Document Logs"


class DocumentEmbedding(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="embeddings")
    embedding = models.JSONField()  # stores the vector as a JSON array [0.12, -0.45, ...]
    model_used = models.CharField(max_length=100, default="all-MiniLM-L6-v2")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Embedding for {self.document.title} ({self.model_used})"


class DocumentKeyword(models.Model):
    KEYWORD_TYPES = [
        ("entity", "Entity"),
        ("keyword", "Keyword"),
        ("topic", "Topic"),
    ]

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="keyword_set")
    keyword = models.CharField(max_length=255)  # <-- missing in your code
    keyword_type = models.CharField(max_length=20, choices=KEYWORD_TYPES, default="keyword")
    weight = models.FloatField(default=1.0)  # importance/frequency score

    def __str__(self):
        return f"{self.keyword} ({self.keyword_type}) - {self.document.title}"


class Event(models.Model):
    EVENT_TYPES = [
        ('meeting', 'Meeting'),
        ('training', 'Training'),
        ('holiday', 'Holiday'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=255)
    start = models.DateTimeField()
    end = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=255, blank=True, null=True)
    type = models.CharField(max_length=50, choices=EVENT_TYPES, default='other')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    is_public = models.BooleanField(default=True)
    is_archived = models.BooleanField(default=False)  # 👈 NEW FIELD

    def __str__(self):
        return f"{self.title} ({self.start.date()})"
    
    class Meta:
        ordering = ["-start"]
        verbose_name = "Event"
        verbose_name_plural = "Events"


class EventLog(models.Model):
    ACTIONS = [
        ("create", "Created"),
        ("edit", "Edited"),
        ("archive", "Archived"),
    ]
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="logs")
    action = models.CharField(max_length=20, choices=ACTIONS)
    performed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="event_logs")
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.event.title} - {self.action} by {self.performed_by.email} at {self.timestamp}"

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Event Log"
        verbose_name_plural = "Event Logs"