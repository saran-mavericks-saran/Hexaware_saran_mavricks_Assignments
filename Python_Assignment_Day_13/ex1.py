class Learner:
    # Step 1: Class variable (shared by ALL learners)
    school = "Python School"

    # Step 2: Constructor (runs when a new Learner is created)
    def __init__(self, learner_id, name):
        self.learner_id = learner_id  # Unique to this student
        self.name = name              # Unique to this student

    # Step 3: Normal (Instance) Method -> uses 'self' (one specific student)
    def show_info(self):
        print(f"ID: {self.learner_id} | Name: {self.name} | School: {self.school}")

    # Step 4: Class Method -> uses 'cls' (the Learner blueprint itself)
    @classmethod
    def from_dict(cls, data):
        # Takes a dictionary and creates a brand-new Learner object
        return cls(learner_id=data["learner_id"], name=data["name"])

    @classmethod
    def update_school(cls, new_school):
        # Changes the school name for ALL learners at once
        cls.school = new_school

    # Step 5: Static Method -> uses neither 'self' nor 'cls' (just a helper)
    @staticmethod
    def check_id(learner_id):
        return len(learner_id) == 3


# ==========================================
# RUNNING THE CODE STEP BY STEP
# ==========================================

# A. Using Static Method (no student object needed yet)
print("Is '101' valid?", Learner.check_id("101"))  # Output: True

# B. Creating a student the NORMAL way (passing values directly)
student1 = Learner("101", "Sam")
student1.show_info()
# Output: ID: 101 | Name: Sam | School: Python School

# C. Creating a student using @classmethod (passing a dictionary)
raw_data = {"learner_id": "102", "name": "Priya"}
student2 = Learner.from_dict(raw_data)
student2.show_info()
# Output: ID: 102 | Name: Priya | School: Python School

# D. Updating a class-wide setting using @classmethod
Learner.update_school("AI Academy")

# Both students now reflect the updated school name!
student1.show_info()  # Output: ID: 101 | Name: Sam | School: AI Academy
student2.show_info()  # Output: ID: 102 | Name: Priya | School: AI Academy