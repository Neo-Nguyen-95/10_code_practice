def class_average(students):
    total_score = sum(student["score"] for student in students)
    return total_score / len(students)

def top_student(students):
    highest_score = max(students, key=lambda student: student["score"])
    return highest_score["name"]

def letter_grade(score):
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"