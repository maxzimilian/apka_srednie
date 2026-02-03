import sys
import os
import json
import time
import customtkinter as ctk
import tkinter as tk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class SubjectRow:
    def __init__(self, master, on_change_callback, on_delete_callback):
        self.master = master
        self.on_change = on_change_callback
        self.on_delete = on_delete_callback
        
        self.frame = ctk.CTkFrame(master)
        self.frame.pack(fill="x", padx=10, pady=5)
        
        # Name
        self.name_entry = ctk.CTkEntry(self.frame, placeholder_text="Nazwa przedmiotu", width=150)
        self.name_entry.pack(side="left", padx=5)
        self.name_entry.bind("<KeyRelease>", lambda e: self.on_change())
        
        # ECTS
        self.ects_entry = ctk.CTkEntry(self.frame, placeholder_text="ECTS", width=50)
        self.ects_entry.pack(side="left", padx=5)
        self.ects_entry.bind("<KeyRelease>", lambda e: self.on_change())
        
        # Components frame
        self.comp_frame = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.comp_frame.pack(side="left", padx=5)
        
        self.components = []
        for name in ["W", "C", "L"]:
            var = tk.BooleanVar(value=False)
            cb = ctk.CTkCheckBox(self.comp_frame, text=name, variable=var, width=50, command=self.toggle_entry)
            
            entry = ctk.CTkEntry(self.comp_frame, width=40, placeholder_text="Ocena")
            entry.pack_forget()
            cb.pack(side="left", padx=2)
            
            self.components.append({"var": var, "cb": cb, "entry": entry, "label": name})
            entry.bind("<KeyRelease>", lambda e: self.on_change())

        # Result display for this subject
        self.res_label = ctk.CTkLabel(self.frame, text="Wynik: 0.00", width=80)
        self.res_label.pack(side="left", padx=10)

        # Delete button
        self.delete_btn = ctk.CTkButton(self.frame, text="X", width=30, fg_color="red", hover_color="#880000", command=lambda: self.on_delete(self))
        self.delete_btn.pack(side="right", padx=5)

    def get_full_data(self):
        comps_data = []
        for comp in self.components:
            comps_data.append({
                "selected": comp["var"].get(),
                "grade": comp["entry"].get()
            })
        
        return {
            "name": self.name_entry.get(),
            "ects": self.ects_entry.get(),
            "components": comps_data
        }

    def load_from_data(self, data):
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, data.get("name", ""))
        
        self.ects_entry.delete(0, "end")
        self.ects_entry.insert(0, data.get("ects", ""))
        
        for i, comp_data in enumerate(data.get("components", [])):
            if i < len(self.components):
                self.components[i]["var"].set(comp_data.get("selected", False))
                self.components[i]["entry"].delete(0, "end")
                self.components[i]["entry"].insert(0, comp_data.get("grade", ""))
        
        self.toggle_entry()

    def toggle_entry(self):
        for comp in self.components:
            if comp["var"].get():
                comp["entry"].pack(side="left", padx=2)
            else:
                comp["entry"].pack_forget()
        self.on_change()

    def get_data(self):
        try:
            ects = float(self.ects_entry.get().replace(",", "."))
        except ValueError:
            ects = 0.0
            
        grades_sum = 0.0
        selected_count = 0
        has_any_grade = False
        
        for comp in self.components:
            if comp["var"].get():
                selected_count += 1
                try:
                    val = float(comp["entry"].get().replace(",", "."))
                    grades_sum += val
                    has_any_grade = True
                except ValueError:
                    # If selected but no grade, it counts as 0 in sum but stays in denominator
                    pass
        
        # Formula: (W + C + L) / NumberOfSelectedComponents * ECTS
        avg_grade = grades_sum / selected_count if selected_count > 0 else 0.0
        weighted = avg_grade * ects
        
        # Update individual label
        self.res_label.configure(text=f"Wynik: {weighted:.2f}")
        
        return {"weighted": weighted, "has_data": has_any_grade or selected_count > 0}

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Kalkulator Stypendium")
        self.geometry("1000x700")
        
        # Lokalne sciezki dla plikow
        if getattr(sys, 'frozen', False):
            application_path = os.path.dirname(sys.executable)
        else:
            application_path = os.path.dirname(os.path.abspath(__file__))
            
        self.data_file = os.path.join(application_path, "data.json")
        self.subjects = []
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        self.header = ctk.CTkLabel(self, text="Kalkulator Średniej i Punktów Stypendialnych", font=("Arial", 24, "bold"))
        self.header.grid(row=0, column=0, pady=20)
        
        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text="Przedmioty")
        self.scroll_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        self.footer = ctk.CTkFrame(self)
        self.footer.grid(row=2, column=0, padx=20, pady=20, sticky="ew")
        
        self.add_btn = ctk.CTkButton(self.footer, text="+ Dodaj przedmiot", command=self.add_subject)
        self.add_btn.pack(side="left", padx=10)
        
        self.save_btn = ctk.CTkButton(self.footer, text="Zapisz", width=100, fg_color="#2b719e", command=self.manual_save)
        self.save_btn.pack(side="left", padx=10)
        
        # Punkty za kolo
        self.kolo_label = ctk.CTkLabel(self.footer, text="Punkty za Koło:")
        self.kolo_label.pack(side="left", padx=5)
        self.kolo_entry = ctk.CTkEntry(self.footer, width=60, placeholder_text="0")
        self.kolo_entry.pack(side="left", padx=5)
        self.kolo_entry.bind("<KeyRelease>", lambda e: self.update_results())
        
        # Podsumowanie
        self.summary_frame = ctk.CTkFrame(self.footer, fg_color="transparent")
        self.summary_frame.pack(side="right", padx=10)
        
        self.avg_label = ctk.CTkLabel(self.summary_frame, text="Średnia Końcowa: 0.00", font=("Arial", 16, "bold"))
        self.avg_label.pack()
        
        self.points_label = ctk.CTkLabel(self.summary_frame, text="Punkty Stypendialne: 0.00", font=("Arial", 18, "bold"), text_color="#1f538d")
        self.points_label.pack()

        # Save status label
        self.status_label = ctk.CTkLabel(self.footer, text="", text_color="green")
        self.status_label.pack(side="right", padx=10)

        # Load existing data or create initial row
        if not self.load_data():
            self.add_subject()

    def add_subject(self):
        row = SubjectRow(self.scroll_frame, self.update_results, self.delete_subject)
        self.subjects.append(row)
        self.update_results()

    def delete_subject(self, row):
        row.frame.destroy()
        self.subjects.remove(row)
        self.update_results()

    def update_results(self):
        total_result_sum = 0.0
        total_ects = 0.0
        
        for s in self.subjects:
            data = s.get_data()
            total_result_sum += data["weighted"]
            
            # Extract ECTS for denominator
            try:
                ects_val = float(s.ects_entry.get().replace(",", "."))
                total_ects += ects_val
            except ValueError:
                pass
        
        # Final Average = Sum(Subject Average * ECTS) / Sum(ECTS)
        final_avg = total_result_sum / total_ects if total_ects > 0 else 0.0
        
        try:
            kolo = float(self.kolo_entry.get().replace(",", "."))
        except ValueError:
            kolo = 0.0
            
        # Scholarship Points = (Final Average * 100) + Koło
        final_points = (final_avg * 100) + kolo
        
        self.avg_label.configure(text=f"Średnia Ważona: {final_avg:.4f}")
        self.points_label.configure(text=f"Punkty Stypendialne: {final_points:.2f}")
        
        # Save data after updating results
        self.save_data()

    def show_status(self, text, color="green"):
        self.status_label.configure(text=text, text_color=color)
        self.after(2000, lambda: self.status_label.configure(text=""))

    def manual_save(self):
        self.save_data()
        self.show_status("Zapisano!")

    def save_data(self):
        data = {
            "kolo": self.kolo_entry.get(),
            "subjects": [s.get_full_data() for s in self.subjects]
        }
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Błąd przy zapisie: {e}")
            self.show_status("Błąd zapisu!", "red")

    def load_data(self):
        if not os.path.exists(self.data_file):
            return False
        
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.kolo_entry.delete(0, "end")
            self.kolo_entry.insert(0, data.get("kolo", ""))
            
            for s_data in data.get("subjects", []):
                row = SubjectRow(self.scroll_frame, self.update_results, self.delete_subject)
                row.load_from_data(s_data)
                self.subjects.append(row)
            
            self.update_results()
            return True
        except Exception as e:
            print(f"Błąd przy odczycie: {e}")
            return False

if __name__ == "__main__":
    app = App()
    app.mainloop()
