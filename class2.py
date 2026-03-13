from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QTableWidgetItem, QMessageBox
from Task import TaskManager
from Person import PersonManager
from datetime import datetime

# Priority mappings
PRIORITY_MAP = {"High": 3, "Medium": 2, "Low": 1}
REVERSE_PRIORITY_MAP = {v: k for k, v in PRIORITY_MAP.items()}

personmanager = PersonManager()

def get_patients_by_caretaker(task_manager, caretaker_id):
    if not task_manager.cursor:
        return []

    try:
        task_manager.cursor.execute(
            "SELECT Patient_ID, Patient_Name FROM Patient WHERE C_ID = ?",
            caretaker_id
        )
        patients = [(row[0], row[1]) for row in task_manager.cursor.fetchall()]
        return personmanager.quick_sort_patients(patients) 

    except Exception as e:
        print("DB Patient Load Error:", e)
        return []


def Load_Patient_List():
    caretaker_id = "C-12"
    patients = get_patients_by_caretaker(task_manager, caretaker_id)

    # Sort by name for binary search
    patients.sort(key=lambda x: x[1].lower())

    typed_text = ui.patientsearch_txt.toPlainText().strip().lower()

    filtered_patients = []

    if typed_text == "":
        filtered_patients = patients  # No search = Show all
    else:
        start_idx = personmanager.prefix_binary_search(patients, typed_text)

        if start_idx != -1:
            # Collect all names with same prefix
            i = start_idx
            while i < len(patients) and patients[i][1].lower().startswith(typed_text):
                filtered_patients.append(patients[i])
                i += 1

    # Load into table widget
    table = ui.patientlist_tasks
    table.setColumnCount(2)
    table.setHorizontalHeaderLabels(["Patient ID", "Patient Name"])
    table.setRowCount(len(filtered_patients))

    for row, (pid, name) in enumerate(filtered_patients):
        table.setItem(row, 0, QTableWidgetItem(pid))
        table.setItem(row, 1, QTableWidgetItem(name))

    ui.patient_task.hide()
    ui.patienttasks_frame.show()


def Open_Tasks(row, column):
    task_manager.save_tasks_to_db()
    global pid

    pid = ui.patientlist_tasks.item(row, 0).text()
    print("Selected Patient:", pid)  # Debug

    task_manager.load_tasks_by_patient(pid)

    # Show patient_task frame
    ui.patient_task.show()
    ui.patienttasks_frame.hide()

    Update_Table()


task_manager = TaskManager()

def Add_Task():
    task_name = ui.taskname_txt.toPlainText().strip()
    task_time = ui.tasktime_dt.dateTime().toPyDateTime()
    task_frequency = ui.taskfrequency.currentText()
    task_priority_text = ui.taskpriority.currentText()
    task_priority = PRIORITY_MAP[task_priority_text]

    if task_time < datetime.now():
        QMessageBox.warning(ui, "Invalid Time", "Task time cannot be in the past!")
        return

    if not task_manager.add_task(task_name, task_time, task_frequency, task_priority):
        QMessageBox.warning(ui, "Error", "Task name cannot be empty!")
        return

    Update_Table()
    ui.taskname_txt.clear()


def Remove_Task():
    selected_row = ui.tasklist.currentRow()
    if selected_row < 0:
        QMessageBox.warning(ui, "No Selection", "Please select a row to delete.")
        return

    name = ui.tasklist.item(selected_row, 0).text()
    time_str = ui.tasklist.item(selected_row, 1).text()
    frequency = ui.tasklist.item(selected_row, 2).text()
    priority_text = ui.tasklist.item(selected_row, 3).text()
    priority = PRIORITY_MAP[priority_text]
    
    time = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")

    task_manager.remove_task(name, time, frequency, priority)
    ui.tasklist.removeRow(selected_row)
    Update_Table()


def Update_Table():
    #tasks = task_manager.get_all_tasks()
    filter_type = ui.taskfilter.currentText()  # e.g., "All", "Today"
    tasks = task_manager.get_filtered_tasks(filter_type)

    ui.tasklist.setRowCount(len(tasks))
    ui.tasklist.setColumnCount(4)
    ui.tasklist.setHorizontalHeaderLabels(["Name", "Date Time", "Frequency", "Priority"])

    for row, (neg_priority, time, name, frequency, pid) in enumerate(tasks):
        priority = -neg_priority

        ui.tasklist.setItem(row, 0, QTableWidgetItem(name))
        ui.tasklist.setItem(row, 1, QTableWidgetItem(time.strftime("%Y-%m-%d %H:%M:%S")))
        ui.tasklist.setItem(row, 2, QTableWidgetItem(frequency))
        ui.tasklist.setItem(row, 3, QTableWidgetItem(REVERSE_PRIORITY_MAP[priority]))


app = QApplication([])
ui = uic.loadUi("carefree1.ui")

ui.patient_task.hide()
ui.patienttasks_frame.show()

ui.taskfeature_btn.clicked.connect(Load_Patient_List)
ui.patientlist_tasks.cellClicked.connect(Open_Tasks)

ui.patientsearch_txt.textChanged.connect(Load_Patient_List)

ui.taskfilter.currentIndexChanged.connect(Update_Table)

# Setup table
ui.tasklist.setColumnCount(4)
ui.tasklist.setHorizontalHeaderLabels(["Name", "Date Time", "Frequency", "Priority"])
ui.tasklist.horizontalHeader().setStretchLastSection(True)

# Add frequency dropdown values
ui.taskfrequency.clear()
ui.taskfrequency.addItems(["Daily", "Alternate Day", "Weekly"])

# Add priority dropdown values
ui.taskpriority.clear()
ui.taskpriority.addItems(["High", "Medium", "Low"])

ui.taskfilter.clear()
ui.taskfilter.addItems(["All", "Today", "Weekly", "Monthly"])

ui.addtask_btn.clicked.connect(Add_Task)
ui.removetask_btn.clicked.connect(Remove_Task)

Update_Table()
ui.show()

# Save all tasks to DB on exit
app.aboutToQuit.connect(task_manager.close)

app.exec()
