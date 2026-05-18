from django import forms
from auth_app.models import User, TokenURL
from admin_app.models import Staff, Document
from django.core.exceptions import ValidationError



class AddStaffForm(forms.ModelForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter email'
    }),       label="Staff Email"
)

    sex = forms.ChoiceField(
        label="Sex",
        choices=[('', 'Select'), ('Male', 'Male'), ('Female', 'Female')],
        widget=forms.Select(attrs={'class': 'form-select'}),required=True
    )
    
    civil_status = forms.ChoiceField(
        label="Civil Status",
        choices=[('', 'Select'), ('Single', 'Single'), ('Married', 'Married'), ('Widowed', 'Widowed'), ('Divorced', 'Divorced')],
        widget=forms.Select(attrs={'class': 'form-select'}),required=True
    )

    educational_attainment = forms.ChoiceField(
        label="Educational Attainment",
        choices=[
            ('', 'Select'), 
            ('No Education', 'No Education'),
            ('Elementary Level', 'Elementary Level'), 
            ('Elementary Graduate', 'Elementary Graduate'),
            ('High School Level', 'High School Level'),
            ('High School Graduate', 'High School Graduate'),
            ('Vocational / TVET', 'Vocational / TVET'),
            ('College Level', 'College Level'),
            ('College Graduate', 'College Graduate'),
            ('Post-Graduate', 'Post-Graduate'),
            ('Not Indicated', 'Not Indicated')
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),required=True
    )

    position = forms.ChoiceField(
        label="Position",
        choices=[
            ('', 'Select'),
            ('LGRC Staff', 'LGRC Staff'),
            ('Researcher', 'Researcher'),
            ('Admin Assistant', 'Admin Assistant'),
            ('Technical Officer', 'Technical Officer')
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),required=True
    )

    place_of_birth = forms.CharField(label="Place of Birth", max_length=100, widget=forms.TextInput(attrs={'class': 'form-control',
        'id': 'placeOfBirthInput',
        'autocomplete': 'off'}),required=True)

    # ✅ Make images required now
    profile_picture = forms.FileField(
        label="Profile Picture",
        required=True,
        widget=forms.ClearableFileInput(attrs={'accept': 'image/png,image/jpeg'})
    )
    id_picture = forms.FileField(
        label="ID Picture",
        required=True,
        widget=forms.ClearableFileInput(attrs={'accept': 'image/png,image/jpeg'})
    )

    class Meta:
        model = Staff
        fields = [
            'email', 'first_name', 'middle_name', 'last_name', 'contact_number',
            'region', 'province', 'city', 'barangay', 'street_address',
            'date_of_birth', 'age', 'sex', 'civil_status', 'educational_attainment',
            'position', 'place_of_birth'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'middle_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Middle name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. +63 09XXXXXXXXX'}),
            'region': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Region'}),
            'province': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Province'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City/Municipality'}),
            'barangay': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Barangay'}),
            'street_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Street address'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'age': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        }


    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_profile_picture(self):
        file = self.cleaned_data.get('profile_picture')
        if not file:
            raise ValidationError("Profile picture is required.")
        if file.content_type not in ['image/jpeg', 'image/png']:
            raise ValidationError("Only JPEG or PNG images are allowed.")
        if file.size > 5 * 1024 * 1024:  # 5MB
            raise ValidationError("Profile picture must be less than 5MB.")
        return file

    def clean_id_picture(self):
        file = self.cleaned_data.get('id_picture')
        if not file:
            raise ValidationError("ID picture is required.")
        if file.content_type not in ['image/jpeg', 'image/png']:
            raise ValidationError("Only JPEG or PNG images are allowed.")
        if file.size > 5 * 1024 * 1024:  # 5MB
            raise ValidationError("ID picture must be less than 5MB.")
        return file
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add "required" class to required fields
        for field_name, field in self.fields.items():
            if field.required:
                field.widget.attrs['required'] = 'required'  # HTML5 validation
                field.label_suffix = ''  # remove ":" Django normally adds
                field.widget.attrs['class'] = field.widget.attrs.get('class', '') + ' required'

class DocumentForm(forms.ModelForm):
    CATEGORY_CHOICES = [
        ('research', 'Research'),
        ('memo', 'Memorandum'),
        ('report', 'Report'),
        ('others', 'Others'),
    ]

    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Document Category'
    )

    description = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter document summary or abstract'}),
        label='Document Description',
        required=False
    )

    class Meta:
        model = Document
        fields = ['title', 'file', 'is_public', 'category', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter document title'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'title': 'Document Title',
            'file': 'Upload File',
            'is_public': 'Make Public',
        }

    def clean_file(self):
        file = self.cleaned_data.get('file')
        max_size_mb = 5
        if file and file.size > max_size_mb * 1024 * 1024:
            raise forms.ValidationError(f"File size should not exceed {max_size_mb}MB.")
        return file

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get("file")
        category = cleaned_data.get("category")

        if file and category:
            if '.' not in file.name:
                self.add_error('file', "Uploaded file does not have a valid extension.")
                return cleaned_data

            ext = file.name.lower().rsplit('.', 1)[-1]

            valid_extensions = {
                'research': ['docx'],
                'memo': ['pdf'],
                'report': ['xlsx'],
                'others': ['pdf', 'docx', 'txt'],
            }

            allowed_exts = valid_extensions.get(category, [])

            if ext not in allowed_exts:
                self.add_error('file', f"For category '{category.title()}', only the following file types are allowed: {', '.join(allowed_exts).upper()}")

        return cleaned_data

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add "required" class to required fields
        for field_name, field in self.fields.items():
            if field.required:
                field.widget.attrs['required'] = 'required'  # HTML5 validation
                field.label_suffix = ''  # remove ":" Django normally adds
                field.widget.attrs['class'] = field.widget.attrs.get('class', '') + ' required'

                
# class AddStakeholderForm(forms.ModelForm):
#     email = forms.EmailField()
#     password = forms.CharField(widget=forms.PasswordInput)

#     class Meta:
#         model = Staff
#         fields = [
#             'first_name', 'middle_name', 'last_name', 'contact_number',
#             'address', 'position', 'region', 'province', 'city',
#             'barangay', 'street_address'
#         ]

# class AddPartnerForm(forms.ModelForm):
#     email = forms.EmailField()
#     password = forms.CharField(widget=forms.PasswordInput)

#     class Meta:
#         model = Partner
#         fields = [
#             'first_name', 'middle_name', 'last_name', 'contact_number',
#             'address', 'company_name', 'region', 'province', 'city',
#             'barangay', 'street_address'
#         ]
