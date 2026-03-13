from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QTableWidgetItem, QMessageBox, QAbstractItemView
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QPushButton, QFileDialog
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtWidgets import QHeaderView
from PyQt5.QtGui import QPixmap, QIcon

from click import password_option
from Patient import PatientManager
from Expense import ExpenseManager
from Task import TaskManager
from Appointment import AppointmentManager
from Person import PersonManager
from datetime import datetime

from model1 import predict
from model2 import predict_2 
import numpy as np
import pandas as pd
import pyodbc 

# call for classes
personmanager = PersonManager()
patient_manager = PatientManager()
task_manager = TaskManager()
appointment_manager = AppointmentManager()
expense_manager = ExpenseManager()

selected_patient_age = None  # will be set after patient selection

# Call for all features 
# Load patients by caretaker ID
def get_patients_by_caretaker(task_manager, caretaker_id):
    if not task_manager.cursor:
        return []

    try:
        task_manager.cursor.execute(
            "SELECT Patient_ID, Patient_Name, Guardian_Contact, Guardian_Comment, Balance FROM Patient WHERE C_ID = ?", #added Balance here too
            (caretaker_id,)  
        )
        # Fetch patients and sort them
        patients = [(row[0], row[1], row[2], row[3], row[4]) for row in task_manager.cursor.fetchall()] #added a row here for balance 
        return personmanager.quick_sort_patients(patients)

    except Exception as e:
        print("DB Patient Load Error:", e)
        return []


# Load and display the patient list
def Load_Patient_List():
    # caretaker ID using username, password from login 
    caretaker_id = personmanager.logged_in_id[0]
    patients = get_patients_by_caretaker(task_manager, caretaker_id)

    patients.sort(key=lambda x: x[1].lower())
    typed_text = ui.patientsearch_txt.text().strip().lower()

    filtered = []
    if typed_text == "":
        filtered = patients
    else:
        start_idx = personmanager.prefix_binary_search(patients, typed_text)
        if start_idx != -1:
            i = start_idx
            while i < len(patients) and patients[i][1].lower().startswith(typed_text):
                filtered.append(patients[i])
                i += 1

    table = ui.patientlist_tasks
    table.setColumnCount(5) #changed Column count to 5 to accomodate balance
    table.setHorizontalHeaderLabels(["Patient ID", "Patient Name", "Guardian Contact", "Message", "Balance"])
    table.setRowCount(len(filtered))

    for row, (pid, name, contact, message, balance) in enumerate(filtered):
        table.setItem(row, 0, QTableWidgetItem(pid))
        table.setItem(row, 1, QTableWidgetItem(name))
        table.setItem(row, 2, QTableWidgetItem(contact))
        table.setItem(row, 3, QTableWidgetItem(message))
        table.setItem(row, 4, QTableWidgetItem(str(balance) if balance is not None else "0.00"))


# Patient Information Functions

# load information for the selected patient
def Open_Information(row, column):
    global current_selected_patient
    patient_id = ui.patientlist_tasks.item(row, 0).text()
    patient_manager.load_patient_information()
    current_selected_patient = patient_manager.get_patient_by_id(patient_id)

    if current_selected_patient is None:
        QMessageBox.warning(ui, "Error", "Patient not found.")
        return

    p = current_selected_patient
    ui.stackedWidget.setCurrentWidget(ui.patientinformation_frame)
    ui.patient_exist = "Yes"

    ui.patientname_txt.setText(str(p.name))
    ui.patientage_txt.setText(str(p.age))
    ui.patientheight_txt.setText(str(p.height))
    ui.patientweight_txt.setText(str(p.weight))
    ui.guardianname_txt.setText(str(p.guardian_name))
    ui.guardiancontact_txt.setText(str(p.guardian_contact))
    ui.patientchildren_txt.setText(str(p.children))
    ui.patientregion.setCurrentText(str(p.region))
    #ui.message_txt.setPlainText("N/A" if p.caretaker_notes is None else str(p.caretaker_notes))

    ui.patientgender_male.setChecked(str(p.gender).lower() == "male")
    ui.patientgender_female.setChecked(str(p.gender).lower() == "female")
    ui.patientsmoker_yes.setChecked(str(p.smoker).lower() == "yes")
    ui.patientsmoker_no.setChecked(str(p.smoker).lower() == "no")

def Open_Guardian_Information(row=None, column=None):
    global current_selected_patient

    # Get ID from guardian UI's currently selected patient
    patient_id = guardian_ui.current_patient_id

    patient_manager.load_patient_information()
    current_selected_patient = patient_manager.get_patient_by_id(patient_id)

    if current_selected_patient is None:
        QMessageBox.warning(guardian_ui, "Error", "Patient not found.")
        return

    p = current_selected_patient
    guardian_ui.stackedWidget.setCurrentWidget(guardian_ui.Guardian_PatientInfo)

    # --- UPDATED BALANCE DISPLAY LOGIC ---
    try:
        db_path = r"D:\Aiza-NED\Data Structures and Algorithms\DSA_Carefree\Carefree_Database.accdb"
        conn_str = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            rf"DBQ={db_path};"
        )
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()

        cursor.execute("SELECT Balance FROM Patient WHERE Patient_ID = ?", (patient_id,))
        balance_data = cursor.fetchone()
        cursor.close()
        conn.close()

        current_balance = balance_data[0] if balance_data and balance_data[0] is not None else 0.00
        guardian_ui.guardianpatientbalance.setText(f"${float(current_balance):.2f}")


    except Exception as e:
        print("DB Balance Fetch Error for Guardian:", e)
        guardian_ui.guardianpatientbalance.setText("N/A")

    guardian_ui.guardianpatientname.setText(str(p.name))
    guardian_ui.guardianpatientage.setText(str(p.age))
    guardian_ui.guardianpatientheight.setText(str(p.height))
    guardian_ui.guardianpatientweight.setText(str(p.weight))
    guardian_ui.guardianUIname.setText(str(p.guardian_name))
    guardian_ui.guardianUIcontact.setText(str(p.guardian_contact))
    guardian_ui.guardianchildren.setText(str(p.children))
    guardian_ui.Guardianpatientregion.setCurrentText(str(p.region))
    guardian_ui.guardianquerybox.setPlainText("N/A" if p.caretaker_notes is None else str(p.caretaker_notes))

    guardian_ui.Guardiangender_male.setChecked(str(p.gender).lower() == "male")
    guardian_ui.Guardiangender_female.setChecked(str(p.gender).lower() == "female")
    guardian_ui.Guardiansmoker_yes.setChecked(str(p.smoker).lower() == "yes")
    guardian_ui.Guardiansmoker_no.setChecked(str(p.smoker).lower() == "no")



# # if a patient id is choosen
# current_selected_patient = None

def on_patient_table_clicked(row, column):
    global current_selected_patient
    if row < 0:
        current_selected_patient = None
        return
    
    patient_id = ui.patientlist_tasks.item(row, 0).text()
    patient_manager.load_patient_information()
    current_selected_patient = patient_manager.get_patient_by_id(patient_id)

    if current_selected_patient is None:
        print(f"Patient ID {patient_id} not found!")

# add patient information
def Add_Patient():
    global current_selected_patient

    selected_row = ui.patientlist_tasks.currentRow()

    # to add new patient
    if current_selected_patient == None:      # No row selected
        print("DEBUG: No row selected → New Patient Mode")
        ui.patient_exist = "No"

        # clear all text boxes
        personmanager.clear_page(ui.patientinformation_frame)
        ui.stackedWidget.setCurrentWidget(ui.patientinformation_frame)
        return

    # Only switch to 'add new patient' mode if no patient is currently selected
    if current_selected_patient is not None:
        # Editing existing patient → load info from DB
        p = current_selected_patient
        ui.patient_exist = "Yes"

        ui.patientname_txt.setText(str(p.name))
        ui.patientage_txt.setText(str(p.age))
        ui.patientheight_txt.setText(str(p.height))
        ui.patientweight_txt.setText(str(p.weight))
        ui.guardianname_txt.setText(str(p.guardian_name))
        ui.guardiancontact_txt.setText(str(p.guardian_contact))
        ui.patientchildren_txt.setText(str(p.children))
        ui.patientregion.setCurrentText(str(p.region))

        ui.patientgender_male.setChecked(str(p.gender).lower() == "male")
        ui.patientgender_female.setChecked(str(p.gender).lower() == "female")
        ui.patientsmoker_yes.setChecked(str(p.smoker).lower() == "yes")
        ui.patientsmoker_no.setChecked(str(p.smoker).lower() == "no")
    else:
        # Adding a new patient → clear fields
        ui.patient_exist = "No"
        personmanager.clear_page(ui.patientinformation_frame)

    # Switch to the information page
    ui.stackedWidget.setCurrentWidget(ui.patientinformation_frame)
    ui.patientlist_tasks.clearSelection()


# remove patient in db
def Remove_Patient():
    selected_row = ui.patientlist_tasks.currentRow()
    if selected_row < 0:
        QMessageBox.warning(ui, "No Selection", "Please select a patient to delete.")
        return

    patient_id = ui.patientlist_tasks.item(selected_row, 0).text()

    # Remove from DB and array
    patient_manager.delete_patient(patient_id)

    # Remove from UI table
    ui.patientlist_tasks.removeRow(selected_row)


# update patient information in array and db
def Save_Patient():
    global current_selected_patient
    caretaker_id = personmanager.logged_in_id[0]

    # Read values from UI
    name = ui.patientname_txt.text().strip()
    age = ui.patientage_txt.text().strip()
    height = ui.patientheight_txt.text().strip()
    weight = ui.patientweight_txt.text().strip()
    guardian_name = ui.guardianname_txt.text().strip()
    guardian_contact = str(ui.guardiancontact_txt.text()).strip()
    children = ui.patientchildren_txt.text().strip()
    region = ui.patientregion.currentText()

    required_fields = [name, age, height, weight, guardian_name, guardian_contact, children]
    if any(field == "" for field in required_fields):
        QMessageBox.warning(None, "Error", "Please fill in all required fields.")
        return

    # Radio buttons
    gender = "Male" if ui.patientgender_male.isChecked() else (
             "Female" if ui.patientgender_female.isChecked() else "")
    
    smoker = "Yes" if ui.patientsmoker_yes.isChecked() else (
             "No" if ui.patientsmoker_no.isChecked() else "")

    # Validations
    if not gender:
        QMessageBox.warning(None, "Error", "Please select gender.")
        return

    if not smoker:
        QMessageBox.warning(None, "Error", "Please select smoker option.")
        return

    # UPDATE EXISTING PATIENT
    if current_selected_patient is not None:
        p = current_selected_patient

        success = patient_manager.update_patient(
            p.Patient_ID, name, gender, int(age), smoker, int(children),
            float(weight), float(height), guardian_name,
            guardian_contact, region
        )

        if success:
            QMessageBox.information(None, "Success", "Patient updated successfully.")
            patient_manager.load_patient_information()

    else:
        # ADD NEW PATIENT
        success = patient_manager.add_patient(
            name, gender, int(age), smoker, int(children), 
            caretaker_id, float(weight), float(height), 
            guardian_name, guardian_contact, region
            )

        if success:
            QMessageBox.information(None, "Success", "Patient added successfully.")
            patient_manager.load_patient_information()


def Add_Query():
    new_value = guardian_ui.guardianquerybox.toPlainText() 
    
    global current_selected_patient

    # Get ID from guardian UI's currently selected patient
    patient_id = guardian_ui.current_patient_id
    
    try:
        conn = pyodbc.connect(
            r"Driver={Microsoft Access Driver (*.mdb, *.accdb)};"
            r"DBQ=D:\Aiza-NED\Data Structures and Algorithms\DSA_Carefree\Carefree_Database.accdb"
        )
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE Patient
            SET Guardian_Comment = ?
            WHERE Patient_ID = ?
        """, (new_value, patient_id))

        conn.commit()
        cursor.close()
        conn.close()

        QMessageBox.information(ui, "Success", "Record updated.")

    except Exception as e:
        QMessageBox.warning(ui, "Error", str(e))



def show_cost_prediction():
    try:
        # --- Read inputs ---
        age_text = ui.patientage_txt.text().strip()
        height_text = ui.patientheight_txt.text().strip()
        weight_text = ui.patientweight_txt.text().strip()
        children_text = ui.patientchildren_txt.text().strip()
        region = ui.patientregion.currentText()

        gender = "Male" if ui.patientgender_male.isChecked() else (
                 "Female" if ui.patientgender_female.isChecked() else "")
        smoker = "Yes" if ui.patientsmoker_yes.isChecked() else (
                 "No" if ui.patientsmoker_no.isChecked() else "")

        # --- Validations ---
        if not age_text or not height_text or not weight_text or not children_text:
            QMessageBox.warning(None, "Error", "Please fill all text fields.")
            return
        if not gender:
            QMessageBox.warning(None, "Error", "Please select gender.")
            return
        if not smoker:
            QMessageBox.warning(None, "Error", "Please select smoker option.")
            return
        if not region:
            QMessageBox.warning(None, "Error", "Please select region.")
            return

        # Convert inputs to correct types
        age = int(age_text)
        height = float(height_text)
        weight = float(weight_text)
        children = int(children_text)

        # Optional: Calculate BMI
        height_m = height / 100  # if height in cm
        bmi = round(weight / (height_m ** 2), 2)

        # Prepare input for model (example: using DataFrame for insurance model)
        input_df = pd.DataFrame([{
            "age": age,
            "sex": gender,
            "bmi": bmi,
            "children": children,
            "smoker": smoker,
            "region": region
        }])

        # --- Predict ---
        prediction = predict_2(input_df)[0]  # replace with your model

        # --- Show prediction ---
        ui.costprediction_txt.setText(str(prediction))

        p = current_selected_patient
        patient_id = p.Patient_ID
        
        predicted_cost = ui.costprediction_txt.setText(f"{prediction:.2f}")      # get value from textbox

        db_path = r"D:\Aiza-NED\Data Structures and Algorithms\DSA_Carefree\Carefree_Database.accdb"
        conn_str = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            rf"DBQ={db_path};"
        )

        conn = pyodbc.connect(conn_str)
        cur = conn.cursor()

        query = "UPDATE Patient SET Charges = ? WHERE Patient_ID = ?"

        cur.execute(query, predicted_cost, patient_id)

        conn.commit()
        conn.close()

    except ValueError:
        QMessageBox.warning(None, "Error", "Numeric fields must contain valid numbers.")
    except Exception as e:
        QMessageBox.warning(None, "Error", f"Prediction failed: {e}")



# Stress Level Predictor Feature

def on_stresslevel_button_clicked():
    ui.status_label.setText("           Stress Level Predictor")

    ui.addpatient_btn.hide()
    ui.removepatient_btn.hide()

    """
    Open patient selection page first, let user choose a patient,
    then redirect to stress level predictor page.
    """
    ui.current_feature = "stress"
    ui.stackedWidget.setCurrentWidget(ui.patienttasks_frame)
    Load_Patient_List()

    # Temporarily connect cellClicked to stress selection handler
    try:
        ui.patientlist_tasks.cellClicked.disconnect()
    except Exception:
        pass
    ui.patientlist_tasks.cellClicked.connect(on_patient_selected_for_stress)


# for predicting stress level feature
def on_patient_selected_for_stress(row, column):
    """When a patient row is clicked, fetch their age and switch to the Stress Predictor."""
    global selected_patient_age

    # Only respond to clicks on the Patient ID column
    if column != 0:
        return

    try:
        pid = ui.patientlist_tasks.item(row, 0).text()
    except Exception:
        print("Unable to read selected patient ID.")
        return

    # Use the cursor from personmanager (the one already connected to the DB)
    cursor = personmanager.cursor
    try:
        cursor.execute("SELECT Age FROM Patient WHERE Patient_ID = ?", (pid,))
        row_data = cursor.fetchone()
        selected_patient_age = int(row_data[0]) if row_data else None
    except Exception as e:
        print("DB error fetching patient age:", e)
        selected_patient_age = None

    # Switch to Stress Predictor page
    ui.stackedWidget.setCurrentWidget(ui.stresslevel_predictor)

# stress level prediction
def Predict_Stress_Level():
    try:
        global selected_patient_age

        # If age wasn't fetched, default to 23
        age = selected_patient_age if selected_patient_age is not None else 23

        sleep_duration = int(ui.sleephours_text.text())
        quality_of_sleep = int(ui.sleepquality_text.text())

        bmi_text = ui.BMIcat_combo.currentText().strip()
        bmi_mapping = {
            'Obese': 0,
            'Normal': 1,
            'Overweight': 2
        }
        bmi_category = bmi_mapping.get(bmi_text, 1)

        physical_activity_level = int(ui.physicalactivity_text.text())
        heart_rate = float(ui.heartrate_text.text())
        daily_steps = int(ui.dailysteps_text.text())

        # Blood Pressure
        systolic, diastolic = map(int, ui.bloodpressure_text.text().split('/'))

        # Sleep efficiency
        sleep_efficiency = sleep_duration * quality_of_sleep

        # Prepare input
        ui_inputs = np.array([
            age, sleep_efficiency, bmi_category,
            physical_activity_level, heart_rate,
            daily_steps, systolic, diastolic
        ]).reshape(1, -1)

        prediction = predict(ui_inputs)
        ui.result_label.setText(f"{prediction}")

    except Exception as e:
        ui.result_label.setText(f"Error: {e}")


# Task functions

# Priority mappings for tasks
PRIORITY_MAP = {"High": 3, "Medium": 2, "Low": 1}
REVERSE_PRIORITY_MAP = {v: k for k, v in PRIORITY_MAP.items()}

# Load tasks for the selected patient
def Open_Tasks(row, column):
    if column != 0:
        return

    task_manager.save_tasks_to_db()
    global pid

    pid = ui.patientlist_tasks.item(row, 0).text()
    print("Selected Patient:", pid)

    task_manager.load_tasks_by_patient(pid)

    ui.stackedWidget.setCurrentWidget(ui.patient_task)

    Update_Table()

# Add a new task to the queue
def Add_Task():
    task_name = ui.taskname_txt.text().strip()
    task_time = ui.tasktime_dt.dateTime().toPyDateTime()
    task_frequency = ui.taskfrequency.currentText()
    task_priority_text = ui.taskpriority.currentText()
    task_priority = PRIORITY_MAP[task_priority_text]
    task_desc = ui.taskdescription_txt.toPlainText().strip()  

    if task_time < datetime.now():
        QMessageBox.warning(ui, "Invalid Time", "Task time cannot be in the past!")
        return

    if not task_manager.add_task(task_name, task_time, task_frequency, task_priority, task_desc):  
        QMessageBox.warning(ui, "Error", "Task name and description cannot be empty!")
        return

    Update_Table()
    ui.taskname_txt.clear()
    ui.taskdescription_txt.clear()  
    ui.tasktime_dt.setDateTime(datetime.now())

# Remove the selected task from the queue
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
    desc = ui.tasklist.item(selected_row, 4).text()
    
    time = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")

    task_manager.remove_task(name, time, frequency, priority, desc)
    ui.tasklist.removeRow(selected_row)
    Update_Table()

# Update the task table based on the selected filter
def Update_Table():
    filter_type = ui.taskfilter.currentText()
    tasks = task_manager.get_filtered_tasks(filter_type)

    # Sort by priority (descending) and then by time
    tasks.sort(key=lambda x: (x[0], x[2]))  

    # Always set headers first
    ui.tasklist.setRowCount(len(tasks))
    ui.tasklist.setColumnCount(5)
    ui.tasklist.setHorizontalHeaderLabels(["Name", "Date Time", "Frequency", "Priority", "Description"])

    for row, (neg_priority, count, time, name, frequency, desc, pid) in enumerate(tasks):
        priority = -neg_priority
        ui.tasklist.setItem(row, 0, QTableWidgetItem(name))
        ui.tasklist.setItem(row, 1, QTableWidgetItem(time.strftime("%Y-%m-%d %H:%M:%S")))
        ui.tasklist.setItem(row, 2, QTableWidgetItem(frequency))
        ui.tasklist.setItem(row, 3, QTableWidgetItem(REVERSE_PRIORITY_MAP[priority]))
        ui.tasklist.setItem(row, 4, QTableWidgetItem(desc))



# Appointment functions

# Load appointments for the selected patient
def Open_Appointments(row=None, column=None):
    global pid

    if login_ui.current_role == "guardian":
        # Guardian already has the patient ID
        pid = guardian_ui.current_patient_id
        guardian_ui.stackedWidget.setCurrentWidget(guardian_ui.Guardian_Appointments)
    else:
        # Caretaker: requires row and column from table click
        if row is None or column is None:
            print("Error: row and column must be provided for caretakers")
            return
        if column != 0:
            return
        pid = ui.patientlist_tasks.item(row, 0).text()

    print("Selected Patient:", pid)

    appointment_manager.current_patient_id = pid
    appointment_manager.load_appointments_by_patient(pid)

    ui.stackedWidget.setCurrentWidget(ui.patient_appointment)
    Update_Appointment_Table()

# Load expenses for the selected patient
def Open_Expenses(row=None, column=None):
    global pid

    if login_ui.current_role == "guardian":
        # Guardian already has the patient ID stored
        pid = guardian_ui.current_patient_id
        guardian_ui.stackedWidget.setCurrentWidget(guardian_ui.Guardian_Finances)

    else:
        # Caretaker requires table row + column
        if row is None or column is None:
            print("Error: row and column must be provided for caretakers")
            return

        if column != 0:
            return

        ####
        ui.stackedWidget.setCurrentWidget(ui.patientexpenses_frame)
        pid = ui.patientlist_tasks.item(row, 0).text()

    print("Selected Patient:", pid)
    expense_manager.current_patient_id = pid
    expense_manager.load_expenses_by_patient(pid)

    Update_Expense_Table()


# Add a new appointment
def Add_Appointment():
    # Assign toolbox values to variables
    client_name = ui.appointmentname_txt.text().strip()
    category = ui.appointmentcategory.currentText()
    appointment_datetime = ui.appointmenttime_dt.dateTime().toPyDateTime()
    description = ui.appointmentdescription_txt.toPlainText().strip()
    patient_id = pid

    # Validate appointment time must not be in the past
    if appointment_datetime < datetime.now():
        QMessageBox.warning(ui, "Invalid Time", "Appointment time cannot be in the past!")
        return

    # Add appointment directly using Appointment class
    appointment_manager.add_appointment(client_name, category, appointment_datetime, patient_id, description)
    Update_Appointment_Table()

    ui.appointmentname_txt.clear()
    ui.appointmentdescription_txt.clear()
    ui.appointmentcategory.setCurrentIndex(0)
    ui.appointmenttime_dt.setDateTime(datetime.now())


# Remove the selected appointment
def Remove_Appointment():
    selected_row = ui.appointmentlist.currentRow()
    if selected_row < 0:
        QMessageBox.warning(ui, "No Selection", "Please select a row to delete.")
        return

    appointment_name = ui.appointmentlist.item(selected_row, 0).text()
    category = ui.appointmentlist.item(selected_row, 1).text()

    # Remove appointment directly using Appointment class
    appointment_manager.remove_appointment(appointment_name, category)
    Update_Appointment_Table()


# Update the appointment table based on the selected filter
def Update_Appointment_Table():
    # Caretaker view
    if login_ui.current_role != "guardian":
        table = ui.appointmentlist
        filter_type = ui.appointmentfilter.currentText()
    else:
        table = guardian_ui.GuardianAppointments_table
        filter_type = guardian_ui.GuardianAppointments_filter.currentText()

    appointments = appointment_manager.get_filtered_appointments(filter_type)

    table.setColumnCount(4)
    table.setHorizontalHeaderLabels(["Name", "Category", "Date Time", "Description"])
    table.setRowCount(len(appointments))

    for row, (dt_val, name, cat, pid_val, desc) in enumerate(appointments):
        dt_str = dt_val.strftime("%Y-%m-%d %H:%M:%S") if isinstance(dt_val, datetime) else str(dt_val)
        table.setItem(row, 0, QTableWidgetItem(str(name)))
        table.setItem(row, 1, QTableWidgetItem(str(cat)))
        table.setItem(row, 2, QTableWidgetItem(dt_str))
        table.setItem(row, 3, QTableWidgetItem(str(desc)))



# Add a new appointment
def Add_Expense():
    # Assign toolbox values to variables
    name = ui.expensename_txt.text().strip()
    category = ui.expensecategory.currentText()
    expense_datetime = datetime.now()
    amount = ui.expenseamount_txt.text()
    patient_id = pid

    if not name:
        QMessageBox.warning(ui, "Input Error", "Please enter the expense name.")
        return

    if not amount:
        QMessageBox.warning(ui, "Input Error", "Please enter the expense amount.")
        return

    try:
        amount = float(amount)
    except ValueError:
        QMessageBox.warning(ui, "Input Error", "Expense amount must be a valid number.")
        return

    # Add appointment directly using Appointment class
    expense_manager.add_expense(name, category, amount, expense_datetime, patient_id)
    Update_Expense_Table()

    ui.expensename_txt.clear()
    ui.expenseamount_txt.clear()
    ui.expensecategory.setCurrentIndex(0)


# Remove the selected appointment
def Remove_Expense():
    row = ui.expenselist.currentRow()
    if row < 0:
        QMessageBox.warning(ui, "Error", "Please select an expense to delete.")
        return


    # Retrieve hidden ID
    item = ui.expenselist.item(row, 0)
    expense_id = item.data(1000)

    if not expense_id:
        QMessageBox.warning(ui, "Error", "Expense ID missing.")
        return

    # Remove from Stack
    expense_manager.remove_expense(expense_id)

    Update_Expense_Table()


# Update the expenses table 
def Update_Expense_Table():

    if login_ui.current_role != "guardian":
        table = ui.expenselist
        
    else:
        table = guardian_ui.GuardianFinance_table
        
    expenses = expense_manager.get_expenses()

    table.setColumnCount(4)
    table.setHorizontalHeaderLabels(["Name", "Category", "Amount", "Date Time"])
      
    table.setRowCount(len(expenses))   

    if not expenses:
        table.setRowCount(0)
        return


    for row, e in enumerate(expenses):
        expense_id, name, category, amount, dt_val, patient_id = e
        dt_str = dt_val.strftime("%Y-%m-%d %H:%M:%S") if hasattr(dt_val, "strftime") else str(dt_val)

        table.setItem(row, 0, QTableWidgetItem(name))
        table.setItem(row, 1, QTableWidgetItem(category))
        table.setItem(row, 2, QTableWidgetItem(str(amount)))
        table.setItem(row, 3, QTableWidgetItem(dt_str))

        # store hidden ID in first cell
        table.item(row, 0).setData(1000, expense_id)


def Add_Balance_By_Guardian():
    patient_id = guardian_ui.current_patient_id
    if not patient_id:
        QMessageBox.warning(guardian_ui, "Error", "No patient selected.")
        return

    # Validate input amount
    try:
        amount_text = guardian_ui.GuardianFinance_Amount.text().strip()
        amount_to_add = float(amount_text)
        if amount_to_add <= 0:
            QMessageBox.warning(guardian_ui, "Error", "Amount must be greater than zero.")
            return
    except ValueError:
        QMessageBox.warning(guardian_ui, "Error", "Please enter a valid numeric amount.")
        return

    try:
        db_path = r"D:\Aiza-NED\Data Structures and Algorithms\DSA_Carefree\Carefree_Database.accdb"
        conn_str = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            rf"DBQ={db_path};"
        )
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()

        # Update balance in DB
        cursor.execute("UPDATE Patient SET Balance = ? WHERE Patient_ID = ?",
                       ((amount_to_add + (cursor.execute("SELECT Balance FROM Patient WHERE Patient_ID = ?", (patient_id,)).fetchone()[0] or 0)), patient_id))
        conn.commit()

        # Fetch updated balance
        cursor.execute("SELECT Balance FROM Patient WHERE Patient_ID = ?", (patient_id,))
        balance_data = cursor.fetchone()
        current_balance = float(balance_data[0]) if balance_data and balance_data[0] is not None else 0.0

        # Update UI
        guardian_ui.guardianpatientbalance.setText(f"${current_balance:.2f}")
        guardian_ui.GuardianFinance_Amount.clear()

        cursor.close()
        conn.close()

        QMessageBox.information(guardian_ui, "Success", f"Balance of ${amount_to_add:.2f} added successfully.")

    except Exception as e:
        QMessageBox.critical(guardian_ui, "Database Error", f"Failed to update balance: {e}")
     


# load patients for infomation feature 
def on_information_button_clicked():
    ui.status_label.setText("           Patient Information")

    ui.addpatient_btn.show()
    ui.removepatient_btn.show()

    global current_selected_patient
    current_selected_patient = None
    Save_All_Data()
    ui.current_feature = "information"
    ui.stackedWidget.setCurrentWidget(ui.patienttasks_frame)
    Load_Patient_List()

    # Disconnect any previous handlers
    try:
        ui.patientlist_tasks.cellClicked.disconnect()
    except Exception:
        pass

    # Connect **information-specific click handler**
    ui.patientlist_tasks.cellClicked.connect(on_patient_table_clicked)


# load patients for tasks feature 
def on_tasks_button_clicked():
    ui.status_label.setText("           Task Manager")

    ui.addpatient_btn.hide()
    ui.removepatient_btn.hide()

    Save_All_Data()

    ui.current_feature = "tasks"
    ui.stackedWidget.setCurrentWidget(ui.patienttasks_frame)
    Load_Patient_List()

    try:
        ui.patientlist_tasks.cellClicked.disconnect()
    except:
        pass
    ui.patientlist_tasks.cellClicked.connect(Open_Tasks)


# load patients for appointments feature 
def on_appointments_button_clicked():
    ui.status_label.setText("           Appointments")

    ui.addpatient_btn.hide()
    ui.removepatient_btn.hide()

    Save_All_Data()

    ui.current_feature = "appointments"
    ui.stackedWidget.setCurrentWidget(ui.patienttasks_frame)
    Load_Patient_List()

    try:
        ui.patientlist_tasks.cellClicked.disconnect()
    except:
        pass

    ui.patientlist_tasks.cellClicked.connect(Open_Appointments)

# load patients for expense feature 
def on_expenses_button_clicked():
    ui.status_label.setText("           Expenses")

    ui.addpatient_btn.hide()
    ui.removepatient_btn.hide()

    Save_All_Data()

    ui.current_feature = "expenses"
    ui.stackedWidget.setCurrentWidget(ui.patienttasks_frame)
    Load_Patient_List()

    try:
        ui.patientlist_tasks.cellClicked.disconnect()
    except:
        pass

    ui.patientlist_tasks.cellClicked.connect(Open_Expenses)


# adeena 
# save all features data from data structures to database
def Save_All_Data():
    task_manager.save_tasks_to_db()
    appointment_manager.save_appointments_to_db()
    expense_manager.save_expenses_to_db()


def Guardian_Role():
    login_ui.current_role = "guardian"
    login_ui.stackedWidget.setCurrentWidget(login_ui.caretakerguardiansignin_frame)

def Caretaker_Role():
    login_ui.current_role = "caretaker"
    login_ui.stackedWidget.setCurrentWidget(login_ui.caretakerchoose_frame)

def Caretaker_Choose_SignIn():
    login_ui.current_role = "caretaker"
    login_ui.stackedWidget.setCurrentWidget(login_ui.caretakerguardiansignin_frame)

def Caretaker_Choose_SignUp():
    login_ui.stackedWidget.setCurrentWidget(login_ui.caretakersignup_frame)


def SignIn():
    username = login_ui.username_txt.text()
    password = login_ui.password_txt.text()

    var = False 

    # verify user in database
    if login_ui.current_role == "caretaker":
        var = personmanager.verify_caretaker_user(username, password)
        if var:
            ui.caretaker_welcome.setText("Welcome, " + personmanager.logged_in_username + "!")
            login_ui.hide()
            ui.show()

    elif login_ui.current_role == "guardian":
        # Verify guardian credentials
        var = personmanager.verify_guardian_user(username, password)

        if var:
            personmanager.logged_in_username = username

            guardian_ui.guardian_welcome.setText("Welcome, " + personmanager.logged_in_username + "!")

            # store guardian ID
            guardian_id = personmanager.logged_in_id[0]  

            # fetch their patients using login username and password
            patients = personmanager.get_patients_by_guardian(username, password)
        
            if not patients:
                QMessageBox.warning(None, "Error", "No patients assigned to this guardian.")
            else:
                # For simplicity, pick the first patient
                pid = patients[0][0]  
                guardian_ui.current_patient_id = pid
                print("Guardian logged in, patient ID:", pid)
            
            login_ui.hide()
            guardian_ui.show()


def SignUp():
    name = login_ui.caretakername_txt.text().strip()
    age = int(login_ui.caretakerage_txt.text().strip())
    gender = login_ui.caretakergender_txt.text().strip()
    contact = login_ui.caretakercontact_txt.text().strip()
    skills = login_ui.caretakerskills_txt.text().strip()

    # create user in database
    personmanager.create_user(name, age, gender, contact, skills)

    login_ui.stackedWidget.setCurrentWidget(login_ui.caretakerguardiansignin_frame)


# calling or all the buttons and functions
app = QApplication([])

login_ui = uic.loadUi("LoginUI.ui")

# hide password characters
login_ui.password_txt.setEchoMode(QLineEdit.Password)

# login ui setup
login_ui.show()
login_ui.stackedWidget.setCurrentWidget(login_ui.role_frame)
login_ui.current_role = None
login_ui.current_caretaker = None

login_ui.caretakerrole_btn.clicked.connect(Caretaker_Role)
login_ui.guardianrole_btn.clicked.connect(Guardian_Role)

login_ui.caretakerchoosesignin_btn.clicked.connect(Caretaker_Choose_SignIn)
login_ui.caretakerchoosesignup_btn.clicked.connect(Caretaker_Choose_SignUp)

login_ui.signin_btn.clicked.connect(SignIn)
login_ui.signup_btn.clicked.connect(SignUp)

# caretaker ui setup
ui = uic.loadUi("CaretakerFeatures.ui")
ui.stackedWidget.setCurrentWidget(ui.front_caretaker)
ui.caretaker_welcome.setText("Welcome, " + personmanager.logged_in_username + "!")

# guardian ui setup
guardian_ui = uic.loadUi("GuardianUI.ui")
guardian_ui.stackedWidget.setCurrentWidget(guardian_ui.front_guardian)
guardian_ui.front_guardian.show()
guardian_ui.guardian_welcome.setText("Welcome, " + personmanager.logged_in_username + "!")

# caretaker ui setup
ui.current_feature = None

# adeena to this for your features too
# load patients after selecting a feature 
ui.patientlist_tasks.cellClicked.connect(on_patient_table_clicked)

if ui.current_feature == "tasks":  
    ui.patientlist_tasks.cellClicked.connect(Open_Tasks)
elif ui.current_feature == "appointments":
    ui.patientlist_tasks.cellClicked.connect(Open_Appointments)
elif ui.current_feature == "expenses":
    ui.patientlist_tasks.cellClicked.connect(Open_Expenses)

ui.stackedWidget.setCurrentWidget(ui.front_caretaker)

ui.informationfeature_btn.clicked.connect(on_information_button_clicked)
ui.taskfeature_btn.clicked.connect(on_tasks_button_clicked)
ui.appointmentfeature_btn.clicked.connect(on_appointments_button_clicked)
ui.expensefeature_btn.clicked.connect(on_expenses_button_clicked)
ui.stresslevelpredictor_btn.clicked.connect(on_stresslevel_button_clicked)

# for patient information feature
ui.patientexist = None

ui.patientregion.clear()
ui.patientregion.addItems(["northeast", "northwest", "southeast", "southwest"])

guardian_ui.Guardianpatientregion.clear()
guardian_ui.Guardianpatientregion.addItems(["northeast", "northwest", "southeast", "southwest"])


ui.addpatient_btn.clicked.connect(Add_Patient)
ui.removepatient_btn.clicked.connect(Remove_Patient)
ui.savepatient_btn.clicked.connect(Save_Patient)

ui.patientlist_tasks.clearSelection()

# make cost prediction
ui.costprediction_btn.clicked.connect(show_cost_prediction)

ui.addpatient_btn.hide()
ui.removepatient_btn.hide()

# for task feature
ui.tasklist.setSelectionBehavior(QAbstractItemView.SelectRows)
ui.tasklist.setSelectionMode(QAbstractItemView.SingleSelection)

ui.patientsearch_txt.textChanged.connect(Load_Patient_List)
ui.taskfilter.currentIndexChanged.connect(Update_Table)

ui.tasklist.setColumnCount(5)  
ui.tasklist.setHorizontalHeaderLabels(["Name", "Date Time", "Frequency", "Priority", "Description"])  
ui.tasklist.horizontalHeader().setStretchLastSection(True)

ui.taskfrequency.clear()
ui.taskfrequency.addItems(["Daily", "Alternate Day", "Weekly"])

ui.taskpriority.clear()
ui.taskpriority.addItems(["High", "Medium", "Low"])

ui.taskfilter.clear()
ui.taskfilter.addItems(["All", "Today", "Weekly", "Monthly"])

ui.addtask_btn.clicked.connect(Add_Task)
ui.removetask_btn.clicked.connect(Remove_Task)

Update_Table()


# for appointment feature
ui.appointmentlist.setSelectionBehavior(QAbstractItemView.SelectRows)
ui.appointmentlist.setSelectionMode(QAbstractItemView.SingleSelection)

guardian_ui.GuardianAppointments_table.setSelectionBehavior(QAbstractItemView.SelectRows)
guardian_ui.GuardianAppointments_table.setSelectionMode(QAbstractItemView.SingleSelection)


ui.appointmentcategory.clear()
ui.appointmentcategory.addItems(["Consultation", "Follow-up", "Medical Test", "Therapy", "Emergency"])

# filter appointments for caretaker and guardian
ui.appointmentfilter.clear()
ui.appointmentfilter.addItems(["All", "Today", "Weekly", "Monthly"])

guardian_ui.GuardianAppointments_filter.clear()
guardian_ui.GuardianAppointments_filter.addItems(["All", "Today", "Weekly", "Monthly"])

ui.appointmentfilter.currentIndexChanged.connect(Update_Appointment_Table)
guardian_ui.GuardianAppointments_filter.currentIndexChanged.connect(Update_Appointment_Table)

ui.addappointment_btn.clicked.connect(Add_Appointment)
ui.removeappointment_btn.clicked.connect(Remove_Appointment)


# for expense feature
ui.expenselist.setSelectionBehavior(QAbstractItemView.SelectRows)
ui.expenselist.setSelectionMode(QAbstractItemView.SingleSelection)

ui.expensecategory.clear()
ui.expensecategory.addItems(["Medication", "Laboratory Tests", "Procedures & Surgery", "Hospitalization", "Emergency"])

ui.addexpense_btn.clicked.connect(Add_Expense)
ui.removeexpense_btn.clicked.connect(Remove_Expense)


#stress predictor feature
ui.stress_predictor_button.clicked.connect(Predict_Stress_Level)

# Ensure the ComboBox is enabled and populated
ui.BMIcat_combo.setEnabled(True)
#ui.BMIcat_combo.setFocusPolicy(Qt.StrongFocus)
ui.BMIcat_combo.clear()
ui.BMIcat_combo.addItems(["Obese", "Normal", "Overweight"])


guardian_ui.GuardianAppointments_btn.clicked.connect(Open_Appointments)

guardian_ui.GuardianFinance_btn.clicked.connect(Open_Expenses)

guardian_ui.GuardianPatientInfo_btn.clicked.connect(Open_Guardian_Information)

guardian_ui.GuardianQuery_btn.clicked.connect(Add_Query)

guardian_ui.GuardianFinanceAddAmt_btn.clicked.connect(Add_Balance_By_Guardian)


def close_program(ui):
    ui.close()

# Use a lambda to pass the argument
ui.closecaretaker_btn.clicked.connect(lambda: close_program(ui))
guardian_ui.closeguardian_btn.clicked.connect(lambda: close_program(guardian_ui))


ui.expenselist.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
ui.expenselist.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

ui.patientlist_tasks.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
ui.patientlist_tasks.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

ui.appointmentlist.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
ui.appointmentlist.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

ui.tasklist.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
ui.tasklist.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

guardian_ui.GuardianAppointments_table.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
guardian_ui.GuardianAppointments_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

guardian_ui.GuardianFinance_table.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
guardian_ui.GuardianFinance_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

# End of program save all data before quitting
app.aboutToQuit.connect(Save_All_Data)
app.exec()