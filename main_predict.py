from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QDialog
from model1 import predict
import numpy as np
#import pandas as pd

class MyApp(QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi("CaretakerFeatures.ui", self)  # Load your .ui file

        # Connect button to function
        self.stress_predictor_button.clicked.connect(self.on_predict)
        self.close_button.clicked.connect(self.close)
    # def get_patient_age(self, patient_id):
    #     conn = sqlite3.connect("your_db.db")
    #     cursor = conn.cursor()
    #     cursor.execute("SELECT age FROM patients WHERE patient_id=?", (patient_id,))
    #     result = cursor.fetchone()
    #     conn.close()
    #     return result[0] if result else None

    def on_predict(self):
        # age = self.get_patient_age(patient_id)
        # if age is None:
        #     self.resultLabel.setText("Patient not found!")
        #     return
        try:
            age=23
            sleep_duration=int(self.sleephours_text.text())
            quality_of_sleep=int(self.sleepquality_text.text())
            bmi_text = self.BMIcat_combo.currentText().strip()
            bmi_mapping = {
                'Obese': 0,
                'Normal': 1,
                'Overweight': 2
            }
            bmi_category = bmi_mapping.get(bmi_text, 1)
            physical_activity_level=int(self.physicalactivity_text.text())
            heart_rate=float(self.heartrate_text.text())
            daily_steps=int(self.dailysteps_text.text())
            blood_pressure=(self.bloodpressure_text.text())
            split_blood_pressure = blood_pressure.split('/')
            sleep_efficiency=sleep_duration*quality_of_sleep
            bmi_category=bmi_category
            ui_inputs=np.array([age, sleep_efficiency, bmi_category, physical_activity_level, heart_rate, daily_steps
                   , split_blood_pressure[0],split_blood_pressure[1]]).reshape(1,-1)
            prediction = predict(ui_inputs)
            self.result_label.setText(f"Predicted Stress Level: {prediction}")
        except Exception as e:
            self.result_label.setText(f"Error: {e}")
