import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QMessageBox
from PyQt5 import uic
from datetime import datetime
import pyodbc

# Import your Patient class
from patient import Patient, Person, CONNECTION_STRING, patients_array

class CaretakerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Load the UI file directly (or use the converted .py file)
        uic.loadUi('CaretakerFeatures.ui', self)
        
        # Initialize
        self.current_patient = None
        
        # Connect menu buttons to pages
        self.setup_navigation()
        
        # Connect Patient Information buttons
        self.setup_patient_info_page()
        
        # Connect Task Manager buttons
        self.setup_task_manager()
        
        # Connect Appointment buttons
        self.setup_appointments()
        
        # Load patients into array at startup
        Patient.Load_Patients_From_DB()
        
        # Show the window
        self.show()
    
    def setup_navigation(self):
        print("Setting up navigation...")  # ADD THIS LINE
        """Connect sidebar buttons to switch pages"""
        self.expensetracker_btn.clicked.connect(lambda: self.stackedWidget.setCurrentWidget(self.expense_tracker))
        self.patientinformation_btn.clicked.connect(lambda: self.stackedWidget.setCurrentWidget(self.patient_information))
        self.taskfeature_btn.clicked.connect(lambda: self.stackedWidget.setCurrentWidget(self.patient_task))
        self.appointmentfeature_btn.clicked.connect(lambda: self.stackedWidget.setCurrentWidget(self.patient_appointment))
        self.stresslevelpredictor_btn.clicked.connect(lambda: self.stackedWidget.setCurrentWidget(self.stresslevel_predictor))
        
        # Set default page
        self.stackedWidget.setCurrentWidget(self.patient_information)
    
    def setup_patient_info_page(self):
        """Setup Patient Information page functionality"""
        # Submit Notes button
        self.pushButton_8.clicked.connect(self.submit_patient_notes)
        
        # Load patient list in the tasks frame
        self.load_patient_list()
        
        # Search functionality
        self.lineEdit_23.textChanged.connect(self.search_patients)
    
    def load_patient_list(self):
        """Load patients into the table"""
        try:
            # Set up table headers
            self.patientlist_tasks.setColumnCount(6)
            self.patientlist_tasks.setHorizontalHeaderLabels([
                'Patient ID', 'Name', 'Age', 'Gender', 'Guardian Contact', 'Region'
            ])
            
            # Clear existing rows
            self.patientlist_tasks.setRowCount(0)
            
            # Add patients from array
            for i, patient in enumerate(patients_array):
                self.patientlist_tasks.insertRow(i)
                self.patientlist_tasks.setItem(i, 0, QTableWidgetItem(str(patient.Patient_ID)))
                self.patientlist_tasks.setItem(i, 1, QTableWidgetItem(str(patient.Name)))
                self.patientlist_tasks.setItem(i, 2, QTableWidgetItem(str(patient.Age)))
                self.patientlist_tasks.setItem(i, 3, QTableWidgetItem(str(patient.Gender)))
                self.patientlist_tasks.setItem(i, 4, QTableWidgetItem(str(patient.Guardian_Contact)))
                self.patientlist_tasks.setItem(i, 5, QTableWidgetItem(str(patient.Patient_Region)))
            
            # Connect row selection to load patient details
            self.patientlist_tasks.cellClicked.connect(self.load_patient_details)
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to load patients: {str(e)}")
    
    def load_patient_details(self, row, column):
        """Load selected patient details into form"""
        try:
            patient_id = self.patientlist_tasks.item(row, 0).text()
            
            # Find patient in array
            patient = None
            for p in patients_array:
                if p.Patient_ID == patient_id:
                    patient = p
                    break
            
            if patient:
                self.current_patient = patient
                # Fill in the form fields
                self.lineEdit_4.setText(str(patient.Name))
                self.lineEdit_5.setText(str(patient.Age))
                self.lineEdit_6.setText(str(patient.Height))
                self.lineEdit_7.setText(str(patient.Weight))
                self.lineEdit_8.setText(str(patient.Guardian_Name))
                self.lineEdit_10.setText(str(patient.Children))
                self.lineEdit_9.setText(str(patient.Smoker))
                self.lineEdit_11.setText(str(patient.Gender))
                self.lineEdit_12.setText(str(patient.Patient_Region))
                self.lineEdit_13.setText(str(patient.Guardian_Contact))
                self.textEdit.setPlainText(str(patient.Caretaker_Notes_Patient or ""))
                
                # Switch to patient information page
                self.stackedWidget.setCurrentWidget(self.patient_information)
        
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to load patient details: {str(e)}")
    
    def submit_patient_notes(self):
        """Submit notes for current patient"""
        if not self.current_patient:
            QMessageBox.warning(self, "Warning", "Please select a patient first!")
            return
        
        try:
            # Get notes from text edit
            notes = self.textEdit.toPlainText()
            
            # Update in database
            connection = pyodbc.connect(CONNECTION_STRING)
            cursor = connection.cursor()
            query = "UPDATE Patient SET Caretaker_Notes_Patient = ? WHERE Patient_ID = ?"
            cursor.execute(query, (notes, self.current_patient.Patient_ID))
            connection.commit()
            connection.close()
            
            # Update in memory
            self.current_patient.Caretaker_Notes_Patient = notes
            
            QMessageBox.information(self, "Success", "Notes saved successfully!")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save notes: {str(e)}")
    
    def search_patients(self, text):
        """Filter patients based on search text"""
        search_text = text.lower()
        
        for i in range(self.patientlist_tasks.rowCount()):
            match = False
            for j in range(self.patientlist_tasks.columnCount()):
                item = self.patientlist_tasks.item(i, j)
                if item and search_text in item.text().lower():
                    match = True
                    break
            
            self.patientlist_tasks.setRowHidden(i, not match)
    
    def setup_task_manager(self):
        """Setup Task Manager page"""
        # Add task button
        self.addtask_btn.clicked.connect(self.add_task)
        
        # Remove task button
        self.removetask_btn.clicked.connect(self.remove_task)
        
        # Setup task categories
        self.taskcategory.addItems(['Medication', 'Exercise', 'Appointment', 'Checkup', 'Other'])
        self.taskfrequency.addItems(['Daily', 'Weekly', 'Monthly', 'One-time'])
        self.taskpriority.addItems(['High', 'Medium', 'Low'])
        self.taskfilter.addItems(['All', 'High Priority', 'Medium Priority', 'Low Priority'])
        
        # Load tasks
        self.load_tasks()
    
    def load_tasks(self):
        """Load tasks into table"""
        # Setup table
        self.tasklist.setColumnCount(6)
        self.tasklist.setHorizontalHeaderLabels([
            'Task Name', 'Category', 'Frequency', 'Priority', 'Date & Time', 'Description'
        ])
    
    def add_task(self):
        """Add a new task"""
        task_name = self.taskname_txt.text()
        category = self.taskcategory.currentText()
        frequency = self.taskfrequency.currentText()
        priority = self.taskpriority.currentText()
        date_time = self.tasktime_dt.dateTime().toString("yyyy-MM-dd HH:mm")
        description = self.taskdescription_txt.toPlainText()
        
        if not task_name:
            QMessageBox.warning(self, "Warning", "Please enter a task name!")
            return
        
        # Add to table
        row = self.tasklist.rowCount()
        self.tasklist.insertRow(row)
        self.tasklist.setItem(row, 0, QTableWidgetItem(task_name))
        self.tasklist.setItem(row, 1, QTableWidgetItem(category))
        self.tasklist.setItem(row, 2, QTableWidgetItem(frequency))
        self.tasklist.setItem(row, 3, QTableWidgetItem(priority))
        self.tasklist.setItem(row, 4, QTableWidgetItem(date_time))
        self.tasklist.setItem(row, 5, QTableWidgetItem(description))
        
        # Clear form
        self.taskname_txt.clear()
        self.taskdescription_txt.clear()
        
        QMessageBox.information(self, "Success", "Task added successfully!")
    
    def remove_task(self):
        """Remove selected task"""
        current_row = self.tasklist.currentRow()
        if current_row >= 0:
            self.tasklist.removeRow(current_row)
            QMessageBox.information(self, "Success", "Task removed successfully!")
        else:
            QMessageBox.warning(self, "Warning", "Please select a task to remove!")
    
    def setup_appointments(self):
        """Setup Appointments page"""
        # Add appointment button
        self.addappointment_btn.clicked.connect(self.add_appointment)
        
        # Remove appointment button
        self.removeappointment_btn.clicked.connect(self.remove_appointment)
        
        # Setup categories
        self.appointmentcategory.addItems(['Doctor Visit', 'Lab Test', 'Therapy', 'Vaccination', 'Other'])
        self.appointmentfilter.addItems(['All', 'Today', 'This Week', 'This Month'])
        
        # Setup table
        self.appointmentlist.setColumnCount(4)
        self.appointmentlist.setHorizontalHeaderLabels([
            'Appointment Name', 'Category', 'Date & Time', 'Description'
        ])
    
    def add_appointment(self):
        """Add a new appointment"""
        appt_name = self.appointmentname_txt.text()
        category = self.appointmentcategory.currentText()
        date_time = self.appointmenttime_dt.dateTime().toString("yyyy-MM-dd HH:mm")
        description = self.appointmentdescription_txt.toPlainText()
        
        if not appt_name:
            QMessageBox.warning(self, "Warning", "Please enter an appointment name!")
            return
        
        # Add to table
        row = self.appointmentlist.rowCount()
        self.appointmentlist.insertRow(row)
        self.appointmentlist.setItem(row, 0, QTableWidgetItem(appt_name))
        self.appointmentlist.setItem(row, 1, QTableWidgetItem(category))
        self.appointmentlist.setItem(row, 2, QTableWidgetItem(date_time))
        self.appointmentlist.setItem(row, 3, QTableWidgetItem(description))
        
        # Clear form
        self.appointmentname_txt.clear()
        self.appointmentdescription_txt.clear()
        
        QMessageBox.information(self, "Success", "Appointment added successfully!")
    
    def remove_appointment(self):
        """Remove selected appointment"""
        current_row = self.appointmentlist.currentRow()
        if current_row >= 0:
            self.appointmentlist.removeRow(current_row)
            QMessageBox.information(self, "Success", "Appointment removed successfully!")
        else:
            QMessageBox.warning(self, "Warning", "Please select an appointment to remove!")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = CaretakerApp()
    sys.exit(app.exec_())

import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QMessageBox, QInputDialog
from PyQt5 import uic
import pyodbc

# CHANGE THIS LINE to match your patient file name
from patient import Patient, Person, CONNECTION_STRING, patients_array
#from Person import PersonManager

class CaretakerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Load the UI file
        uic.loadUi('CaretakerFeatures.ui1', self)  # Change to just 'CaretakerFeatures.ui' after renaming
        
        self.current_patient = None
        
        # Load patients from database at startup
        Patient.Load_Patients_From_DB()
        print(f"=== Loaded {len(patients_array)} patients from database ===")
        
        # Connect sidebar navigation buttons
        self.setup_navigation()
        
        # Connect Patient Management buttons (patienttasks_frame page)
        self.setup_patient_management()
        
        # Connect Patient Information page
        self.setup_patient_information()
        
        # Show the window
        self.test_buttons()  # ADD THIS LINE
        self.show()
        print("=== Application started successfully ===")

        def test_buttons(self):

            """Test if buttons exist"""
        print("\n=== TESTING BUTTONS ===")
        print(f"addpatient_btn exists: {hasattr(self, 'addpatient_btn')}")
        print(f"removepatient_btn exists: {hasattr(self, 'removepatient_btn')}")
        print(f"patientlist_tasks exists: {hasattr(self, 'patientlist_tasks')}")
        print(f"stackedWidget exists: {hasattr(self, 'stackedWidget')}")
        print("=== END TEST ===\n")
    
    def setup_navigation(self):
        """Connect sidebar buttons to switch pages"""
        print("Setting up navigation...")
        
        self.expensetracker_btn.clicked.connect(lambda: self.switch_page(self.expense_tracker))
        self.patientinformation_btn.clicked.connect(lambda: self.switch_page(self.patienttasks_frame))
        self.taskfeature_btn.clicked.connect(lambda: self.switch_page(self.patient_task))
        self.appointmentfeature_btn.clicked.connect(lambda: self.switch_page(self.patient_appointment))
        self.stresslevelpredictor_btn.clicked.connect(lambda: self.switch_page(self.stresslevel_predictor))
        
        # Set default page to patient tasks frame
        self.stackedWidget.setCurrentWidget(self.patienttasks_frame)
        
        print("Navigation setup complete!")
    
    def switch_page(self, page):
        """Switch to a different page"""
        self.stackedWidget.setCurrentWidget(page)
        print(f"Switched to page: {page.objectName()}")
    
    def setup_patient_management(self):
        """Setup Patient Management page (patienttasks_frame)"""
        print("Setting up patient management page...")
        
        # Setup table columns
        self.patientlist_tasks.setColumnCount(6)
        self.patientlist_tasks.setHorizontalHeaderLabels([
            'Patient ID', 'Name', 'Age', 'Gender', 'Guardian Contact', 'Region'
        ])
        
        # Connect buttons
        self.addpatient_btn.clicked.connect(self.add_patient)
        self.removepatient_btn.clicked.connect(self.remove_patient)
        
        # Connect search
        self.patientsearch_txt.textChanged.connect(self.search_patients)
        
        # Connect table row click to load patient details
        self.patientlist_tasks.cellClicked.connect(self.load_patient_to_info_page)
        
        # Load initial patient list
        self.load_patient_list()
        
        print("Patient management page setup complete!")
    
    def setup_patient_information(self):
        """Setup Patient Information page functionality"""
        print("Setting up patient information page...")
        
        # Submit Notes button
        self.pushButton_8.clicked.connect(self.update_patient_info)
        
        print("Patient information page setup complete!")
    
    def load_patient_list(self):
        """Load all patients into the table"""
        print("\n--- Loading patient list ---")
        
        # Reload from database
        Patient.Load_Patients_From_DB()
        
        # Clear table
        self.patientlist_tasks.setRowCount(0)
        
        # Add patients to table
        for i, patient in enumerate(patients_array):
            self.patientlist_tasks.insertRow(i)
            self.patientlist_tasks.setItem(i, 0, QTableWidgetItem(str(patient.Patient_ID or "")))
            self.patientlist_tasks.setItem(i, 1, QTableWidgetItem(str(patient.Name or "")))
            self.patientlist_tasks.setItem(i, 2, QTableWidgetItem(str(patient.Age or "")))
            self.patientlist_tasks.setItem(i, 3, QTableWidgetItem(str(patient.Gender or "")))
            self.patientlist_tasks.setItem(i, 4, QTableWidgetItem(str(patient.Guardian_Contact or "")))
            self.patientlist_tasks.setItem(i, 5, QTableWidgetItem(str(patient.Patient_Region or "")))
        
        self.patientlist_tasks.resizeColumnsToContents()
        print(f"Loaded {len(patients_array)} patients into table")
    
    def search_patients(self, text):
        """Filter patients in table based on search text"""
        search_text = text.lower()
        
        for i in range(self.patientlist_tasks.rowCount()):
            match = False
            for j in range(self.patientlist_tasks.columnCount()):
                item = self.patientlist_tasks.item(i, j)
                if item and search_text in item.text().lower():
                    match = True
                    break
            self.patientlist_tasks.setRowHidden(i, not match)
    
    def load_patient_to_info_page(self, row, column):
        """Load selected patient from table and switch to info page"""
        print(f"\n--- Loading patient from row {row} ---")
        
        patient_id = self.patientlist_tasks.item(row, 0).text()
        
        # Find patient in array
        self.current_patient = None
        for p in patients_array:
            if str(p.Patient_ID) == patient_id:
                self.current_patient = p
                break
        
        if self.current_patient:
            print(f"Found patient: {self.current_patient.Patient_ID} - {self.current_patient.Name}")
            
            # Fill the patient information form
            self.lineEdit_4.setText(str(self.current_patient.Name or ""))
            self.lineEdit_5.setText(str(self.current_patient.Age or ""))
            self.lineEdit_6.setText(str(self.current_patient.Height or ""))
            self.lineEdit_7.setText(str(self.current_patient.Weight or ""))
            self.lineEdit_8.setText(str(self.current_patient.Guardian_Name or ""))
            self.lineEdit_10.setText(str(self.current_patient.Children or ""))
            self.lineEdit_9.setText(str(self.current_patient.Smoker or ""))
            self.lineEdit_11.setText(str(self.current_patient.Gender or ""))
            self.lineEdit_12.setText(str(self.current_patient.Patient_Region or ""))
            self.lineEdit_13.setText(str(self.current_patient.Guardian_Contact or ""))
            self.textEdit.setPlainText(str(self.current_patient.Caretaker_Notes_Patient or ""))
            
            # Switch to patient information page
            self.stackedWidget.setCurrentWidget(self.patient_information)
            
            print("Patient loaded and switched to information page")
    
    def add_patient(self):
        """Add a new patient through input dialogs"""
        print("\n=== ADD PATIENT clicked ===")
        
        try:
            # Get patient information through dialogs
            name, ok = QInputDialog.getText(self, "Add Patient", "Enter Patient Name:")
            if not ok or not name.strip():
                print("Cancelled: No name provided")
                return
            
            age, ok = QInputDialog.getInt(self, "Add Patient", "Enter Patient Age:", 30, 0, 150)
            if not ok:
                print("Cancelled: No age provided")
                return
            
            gender_options = ["Male", "Female", "Other"]
            gender, ok = QInputDialog.getItem(self, "Add Patient", "Select Gender:", gender_options, 0, False)
            if not ok:
                print("Cancelled: No gender provided")
                return
            
            height, ok = QInputDialog.getDouble(self, "Add Patient", "Enter Height (cm):", 170.0, 0.0, 300.0, 1)
            if not ok:
                print("Cancelled: No height provided")
                return
            
            weight, ok = QInputDialog.getDouble(self, "Add Patient", "Enter Weight (kg):", 70.0, 0.0, 500.0, 1)
            if not ok:
                print("Cancelled: No weight provided")
                return
            
            guardian_name, ok = QInputDialog.getText(self, "Add Patient", "Enter Guardian Name:")
            if not ok or not guardian_name.strip():
                print("Cancelled: No guardian name provided")
                return
            
            guardian_contact, ok = QInputDialog.getText(self, "Add Patient", "Enter Guardian Contact:")
            if not ok or not guardian_contact.strip():
                print("Cancelled: No guardian contact provided")
                return
            
            smoker_options = ["No", "Yes"]
            smoker, ok = QInputDialog.getItem(self, "Add Patient", "Is Patient a Smoker?", smoker_options, 0, False)
            if not ok:
                smoker = "No"
            
            children, ok = QInputDialog.getInt(self, "Add Patient", "Number of Children:", 0, 0, 20)
            if not ok:
                children = 0
            
            region, ok = QInputDialog.getText(self, "Add Patient", "Enter Patient Region:")
            if not ok:
                region = ""
            
            caretaker_id, ok = QInputDialog.getText(self, "Add Patient", "Enter Caretaker ID (optional):")
            if not ok:
                caretaker_id = ""
            
            # Create Patient object
            print(f"Creating patient: {name}")
            patient = Patient(
                name=name.strip(),
                password="",  # Will be auto-generated
                gender=gender,
                age=age,
                smoker=smoker,
                children=children,
                weight=weight,
                height=height,
                guardian_name=guardian_name.strip(),
                guardian_contact=guardian_contact.strip(),
                received_id=caretaker_id.strip(),
                caretaker_notes_patient="",
                patient_region=region.strip(),
                picture=""
            )
            
            # Add to database
            success = patient.Add_Patient_Click()
            
            if success:
                print(f"✓ Patient added! ID: {patient.Patient_ID}, Password: {patient.Password}")
                QMessageBox.information(
                    self,
                    "Success",
                    f"Patient added successfully!\n\n"
                    f"Patient ID: {patient.Patient_ID}\n"
                    f"Password: {patient.Password}\n\n"
                    f"⚠️ IMPORTANT: Save this password!"
                )
                
                # Reload patient list
                self.load_patient_list()
            else:
                print("✗ Failed to add patient")
                QMessageBox.warning(self, "Error", "Failed to add patient to database!")
        
        except Exception as e:
            print(f"✗ Error: {str(e)}")
            QMessageBox.critical(self, "Error", f"Error adding patient:\n{str(e)}")
    
    def remove_patient(self):
        """Remove selected patient from database"""
        print("\n=== REMOVE PATIENT clicked ===")
        
        # Get selected row
        current_row = self.patientlist_tasks.currentRow()
        
        if current_row < 0:
            QMessageBox.warning(self, "Warning", "Please select a patient from the table first!")
            print("No patient selected")
            return
        
        # Get patient info from table
        patient_id = self.patientlist_tasks.item(current_row, 0).text()
        patient_name = self.patientlist_tasks.item(current_row, 1).text()
        guardian_contact = self.patientlist_tasks.item(current_row, 4).text()
        
        # Confirm deletion
        reply = QMessageBox.question(
            self,
            'Confirm Deletion',
            f"Are you sure you want to delete this patient?\n\n"
            f"ID: {patient_id}\n"
            f"Name: {patient_name}\n\n"
            f"This action cannot be undone!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                print(f"Deleting patient: {patient_id} - {patient_name}")
                
                # Delete from database and array
                Patient.Delete_Patient_From_Array_And_DB(guardian_contact)
                
                print("✓ Patient deleted successfully!")
                QMessageBox.information(self, "Success", "Patient deleted successfully!")
                
                # Reload patient list
                self.load_patient_list()
                
            except Exception as e:
                print(f"✗ Error deleting patient: {str(e)}")
                QMessageBox.critical(self, "Error", f"Error deleting patient:\n{str(e)}")
        else:
            print("Deletion cancelled by user")
    
    def update_patient_info(self):
        """Update patient information (Submit Notes button)"""
        print("\n=== UPDATE PATIENT INFO clicked ===")
        
        if not self.current_patient:
            QMessageBox.warning(self, "Warning", "No patient selected! Please select a patient from the list first.")
            return
        
        try:
            print(f"Updating patient: {self.current_patient.Patient_ID}")
            
            # Get updated values from form
            self.current_patient.Name = self.lineEdit_4.text().strip()
            self.current_patient.Age = int(self.lineEdit_5.text() or 0)
            self.current_patient.Height = float(self.lineEdit_6.text() or 0)
            self.current_patient.Weight = float(self.lineEdit_7.text() or 0)
            self.current_patient.Guardian_Name = self.lineEdit_8.text().strip()
            self.current_patient.Children = int(self.lineEdit_10.text() or 0)
            self.current_patient.Smoker = self.lineEdit_9.text().strip()
            self.current_patient.Gender = self.lineEdit_11.text().strip()
            self.current_patient.Patient_Region = self.lineEdit_12.text().strip()
            self.current_patient.Guardian_Contact = self.lineEdit_13.text().strip()
            self.current_patient.Caretaker_Notes_Patient = self.textEdit.toPlainText().strip()
            
            # Update in database
            self.current_patient.Update_Patient_Click(self.current_patient.Patient_ID)
            
            print("✓ Patient updated successfully!")
            QMessageBox.information(self, "Success", "Patient information updated successfully!")
            
            # Reload patient list
            self.load_patient_list()
            
        except ValueError as e:
            print(f"✗ Validation error: {str(e)}")
            QMessageBox.warning(self, "Validation Error", "Please enter valid numbers for Age, Height, Weight, and Children!")
        except Exception as e:
            print(f"✗ Error updating patient: {str(e)}")
            QMessageBox.critical(self, "Error", f"Error updating patient:\n{str(e)}")


if __name__ == '__main__':
    print("\n" + "="*50)
    print("PATIENT MANAGEMENT SYSTEM")
    print("="*50)
    
    app = QApplication(sys.argv)
    window = CaretakerApp()
    
    print("="*50)
    print("Application running... (Close window to exit)")
    print("="*50 + "\n")
    
    sys.exit(app.exec_())