function previewImage(event) {
    const input = event.target;
    const reader = new FileReader();
    reader.onload = function() {
        const preview = document.getElementById('profilePreview');
        preview.src = reader.result;
    };
    if (input.files && input.files[0]) {
        reader.readAsDataURL(input.files[0]);
    }
}

function updateSections() {
    const year = document.getElementById('year').value;
    const sectionSelect = document.getElementById('section');

    // Clear existing options
    sectionSelect.innerHTML = '<option value="" disabled selected>Select a section</option>';

    // Sections mapped to years
    const sectionsByYear = {
        1: ['1A', '1B', '1C', '1D'],
        2: ['2A', '2B', '2C', '2D'],
        3: ['3A', '3B', '3C', '3D'],
        4: ['4A', '4B', '4C', '4D'],
    };

    // Populate sections based on the selected year
    if (sectionsByYear[year]) {
        sectionsByYear[year].forEach(section => {
            const option = document.createElement('option');
            option.value = section;
            option.textContent = section;
            sectionSelect.appendChild(option);
        });
    }
}

// Trigger section update on page load based on default year
document.addEventListener('DOMContentLoaded', function () {
    updateSections();
});

function calculateAge() {
    const birthdateInput = document.getElementById('birthdate');
    const ageInput = document.getElementById('age');

    if (birthdateInput.value) {
        const birthDate = new Date(birthdateInput.value);
        const today = new Date();

        let age = today.getFullYear() - birthDate.getFullYear();
        const monthDiff = today.getMonth() - birthDate.getMonth();
        const dayDiff = today.getDate() - birthDate.getDate();

        // Adjust age if the birth date has not yet occurred this year
        if (monthDiff < 0 || (monthDiff === 0 && dayDiff < 0)) {
            age--;
        }

        ageInput.value = age > 0 ? age : 0; // Prevent negative ages
    } else {
        ageInput.value = ''; // Clear age if birthdate is cleared
    }
}

function showTable(tableId) {
    document.querySelectorAll('.table-container').forEach(function(table) {
        table.style.display = 'none';
    });
    document.getElementById(tableId).style.display = 'block';
}




document.getElementById('course').addEventListener('change', function () {
  const course = this.value;
  const semester = document.getElementById('semester').value || "1st Semester";
  const subjectsContainer = document.getElementById('subjects-container');

  if (!course || !semester) {
      subjectsContainer.innerHTML = '<p class="text-warning">Please select a course and semester to view subjects.</p>';
      return;
  }

  fetch('assets/js/courses.json')
      .then(response => response.json())
      .then(data => {
          const subjects = data[course]?.["1st Year"]?.[semester] || [];
          if (subjects.length === 0) {
              subjectsContainer.innerHTML = '<p class="text-danger">No subjects available for this course and semester.</p>';
          } else {
              subjectsContainer.innerHTML = `
                  <h5>Subjects:</h5>
                  <ul>
                      ${subjects.map((subject, index) =>
                          `<li><input type="checkbox" name="subjects[]" value="${subject}" id="subject-${index}" checked>
                          <label for="subject-${index}">${subject}</label></li>`
                      ).join('')}
                  </ul>
              `;
          }
      })
      .catch(error => {
          console.error('Error loading subjects:', error);
          subjectsContainer.innerHTML = '<p class="text-danger">Unable to load subjects. Please try again later.</p>';
      });
});
