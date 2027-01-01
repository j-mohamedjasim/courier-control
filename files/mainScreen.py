import customtkinter as ct
from tkinter import messagebox, filedialog
from tkinter import ttk
import requests
import threading
from PIL import Image, ImageTk
import os
import sys
import re
from datetime import datetime, timedelta
from contextlib import ExitStack
import json
import threading

today = datetime.now().date()

documents = ['Payslip', 'Driving License', 'Birth Certificate', 'Proof Of Address']
driver_status_list = ['Active', 'Sacked', 'Suspended', 'LTS', 'Sick']

next_15_days = [(datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(15)]

def resource_path(relative_path):
    base_path = getattr(
        sys,
        "_MEIPASS",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
    )
    return os.path.join(base_path, relative_path)

def allow_numbers_only(P):
    if P == "":
        return True
    return P.isdigit()

def allow_decimal(P):
    if P == "":
        return True
    return bool(re.fullmatch(r"\d+(\.\d{0,2})?", P))

def allow_date_chars(P):
    if len(P) > 10:
        return False
    return all(ch.isdigit() or ch == "-" for ch in P)
    

def format_date(event=None, date_entry=None):
    # Let Backspace/Delete remove characters without immediately re-adding '-'
    if event and event.keysym in ("BackSpace", "Delete"):
        return

    digits = "".join(ch for ch in date_entry.get() if ch.isdigit())[:8]

    if len(digits) <= 4:
        formatted = digits
    elif len(digits) <= 6:
        formatted = f"{digits[:4]}-{digits[4:]}"
    else:
        formatted = f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"

    if date_entry.get() != formatted:
        date_entry.delete(0, "end")
        date_entry.insert(0, formatted)
        date_entry.icursor("end")

def messagebox_error(field):
    ret = messagebox.showerror('Error', f'{field} field cannot be left empty or should be in correct format.\n\nIf any issues, please contact app owner at j.mohamedjasim@outlook.com')
    return ret

def is_valid_date(date_str: str, fmt: str = "%Y-%m-%d") -> bool:
    try:
        datetime.strptime(date_str.strip(), fmt)
        return True
    except ValueError:
        return False

def main_screen(root, goBack, email=None, username=None, company=None, name=None, job_title=None, subscription=None):

    def clear_widgets(activeWidget):
        for widget in frame2.winfo_children():
            widget.destroy()

        if activeWidget == "dash":
            dash_label.configure(fg_color="black")
            driver_label.configure(fg_color="transparent")
            data_label.configure(fg_color="transparent")
            vehicle_label.configure(fg_color="transparent")
        elif activeWidget == "add driver":
            driver_label.configure(fg_color="black")
            data_label.configure(fg_color="transparent")
            dash_label.configure(fg_color="transparent")
            vehicle_label.configure(fg_color="transparent")
        elif activeWidget == "add data":
            data_label.configure(fg_color="black")
            driver_label.configure(fg_color="transparent")
            dash_label.configure(fg_color="transparent")
            vehicle_label.configure(fg_color="transparent")
        elif activeWidget == "vehicle":
            data_label.configure(fg_color="transparent")
            driver_label.configure(fg_color="transparent")
            dash_label.configure(fg_color="transparent")
            vehicle_label.configure(fg_color="black")

    for widget in root.winfo_children():
        widget.grid_remove()

    root.title("Main Window")
    root.geometry("950x900")

    frame = ct.CTkScrollableFrame(root, label_text='Menu', width=50, height=850)
    frame.pack(side='left', padx=10, pady=5)
    frame._scrollbar.grid_forget()

    frame2 = ct.CTkScrollableFrame(root, label_text='')
    frame2.pack(side='right', padx=5, pady=5, expand=True, fill='both')

    def add_driver(event=None):
        clear_widgets("add driver")

        selected_docs = {}
        PLACEHOLDER = "Select a Document"

        def get_docs(slot_key: str, doc_type: str, entry, event=None):
            if not doc_type or doc_type == PLACEHOLDER:
                return
            
            file_path = filedialog.askopenfilename(
                title=f"Select {doc_type}",
                filetypes=[
                    ("Documents & Images", "*.pdf *.png *.jpg *.jpeg"),
                    ("PDF files", "*.pdf"),
                    ("Images", "*.png *.jpg *.jpeg"),
                    ("All files", "*.*"),
                ],
            )

            if not file_path:
                return

            selected_docs[slot_key] = file_path

            entry.delete(0,'end')
            entry.insert(0, os.path.basename(file_path))

        def collect_docs_for_upload():
            payload = []

            for slot_key, var, entry in doc_rows:
                doc_type = var.get()
                file_path = selected_docs.get(slot_key)
                if doc_type and doc_type != PLACEHOLDER and file_path:
                    payload.append((doc_type, file_path))
            return payload

        def submit_form_func():
            get_company = companyList.get()#default value as 'Select Company'
            if get_company == 'Select Company':
                messagebox_error('Company')
                companyList.focus_set()
                return
            first_name = fName.get().strip().title()
            if first_name == '':
                messagebox_error('First Name')
                fName.focus_set()
                return
            last_name = lName.get().strip().title()
            if last_name == '':
                messagebox_error('Last Name')
                lName.focus_set()
            work_address = workAddress.get().strip()#default value as 'Select Work Address'
            if work_address == 'Select Work Address':
                messagebox_error('Work Address')
                workAddress.focus_set()
            address_1 = address1.get().strip().title()
            address_2 = address2.get().strip().title()
            if not address_1 and not address_2:
                messagebox_error('Address')
                if not address_1:
                    address1.focus_set()
                elif not address_2:
                    address2.focus_set()
                return
            contact_no = contact.get().strip()
            if len(contact_no) > 11 or len(contact_no) < 11:
                messagebox.showerror('Error', 'Please select valid contact number')
                contact.focus_set()
                return
            city_address = city.get().strip().title()
            if not city_address:
                messagebox_error('City')
                city.focus_set()
                return
            postcode_address = postcode.get().strip().upper()
            if not postcode_address:
                messagebox_error('Postcode')
                postcode.focus_set()
                return
            email_address = email.get().strip().lower()
            if not email_address:
                messagebox_error('Email')
                email.focus_set()
                return
            dbs_check = dbsChecks.get()#default value as 'DBS Checks'
            if dbs_check == 'DBS Checks':
                messagebox_error('Select DBS Check')
                dbsChecks.focus_set()
                return
            driving_licence = licence_no.get().strip().upper()
            if not driving_licence and len(driving_licence) != 11:
                messagebox.showerror('Error', 'Please enter valid driving licence')
                licence_no.focus_set()
                return
            licence_expire_date = expire_date.get().strip()
            date_check = is_valid_date(licence_expire_date)
            if not licence_expire_date:
                messagebox_error('Licence Expire Date')
                expire_date.focus_set()
                return
            if not date_check:
                messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                return
            date_of_birth = dob.get().strip()
            if not date_of_birth:
                messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                dob.focus_set()
                return
            dob_check = is_valid_date(date_of_birth)
            if not dob_check:
                messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                return
            payment_type = payment.get()#default value as 'Payment Type'
            if payment_type == 'Payment Type':
                messagebox_error('Payment type')
                payment.focus_set()
                return
            stop_price = stop_rate.get()#default value as 'Stop Rate Type' if stop rate is selected from payment_type
            standard_price = standard_rate.get().strip()#rate if standard is selected from stop_price
            variable_stop_from = variable_rate_from.get().strip()#stop number from if variable is selected from stop_price
            variable_price_from = variable_rate_price.get().strip()#price number from if variable is selected from stop_price
            variable_stop_to = after_variable.get().strip()#stop number to if variable is selected from stop_price
            variable_price_to = after_variable_price.get().strip()#price number to if variable is selected from stop_price
            day_price = other_rate.get().strip()#price number if Day Rate is selected from payment_type
            if payment_type == 'Stop Rate':
                if stop_price == 'Stop Rate Type':
                    messagebox_error('Stop Rate')
                    stop_rate.focus_set()
                    return
                elif stop_price == 'Standard':
                    if not standard_price:
                        messagebox_error('The standard price')
                        standard_rate.focus_set()
                        return
                elif stop_price == 'Variable':
                    if not variable_stop_from or not variable_price_from or not variable_stop_to or not variable_price_to:
                        messagebox_error('Stop number and stop price')
                        if not variable_stop_from:
                            variable_rate_from.focus_set()
                            return
                        elif not variable_price_from:
                            variable_rate_price.focus_set()
                            return
                        elif not variable_stop_to:
                            after_variable.focus_set()
                            return
                        else:
                            after_variable_price.focus_set()
                            return
                        
            elif payment_type == 'Day Rate':
                if not day_price:
                    messagebox_error('Day rate')
                    return

            bank = bank_name.get().strip().title()
            if not bank:
                messagebox_error('Bank Name')
                bank_name.focus_set()
                return
            name = full_name.get().strip().title()
            if not name:
                full_name.focus_set()
                return
            account = account_no.get().strip()
            if not account:
                account_no.focus_set()
                return
            bank_sort_code = sort_code.get().strip()
            if not bank_sort_code:
                sort_code.focus_set()
                return
            ref = reference.get().strip()
            bonus = auto_bonus_var.get()#check box. below will appear if intvar is 1
            bonus_after_stop = after_stop_var.get()#check box. below will appear if intvar is 1
            stop_no = no_stop.get().strip()#valid if above is 1
            bonus_price = bonus_amount.get().strip()#valid if bonus checkbox is 1
            if bonus == 1:
                if not bonus_price:
                    messagebox_error('Bonus price')
                    bonus_amount.focus_set()
                    return
                if bonus_after_stop == 1:
                    if not stop_no:
                        messagebox_error('Bonus Stop')
                        no_stop.focus_set()
                        return
            completed_education = education_level.get().strip()
            university = college.get().strip()
            date_graduated = graduation_date.get().strip()
            full_name_1 = full_name1.get().strip().title()
            if not full_name_1:
                messagebox_error('1st Emergency Contact Name')
                full_name1.focus_set()
                return
            full_address_1 = full_address1.get().strip().title()
            if not full_address_1:
                messagebox_error('1st Emergency Contact Address')
                full_address1.focus_set()
                return
            contact_1 = phone1.get().strip()
            if not contact_1 or len(contact_1) != 11:
                messagebox_error('1st Emergency Contact number')
                phone1.focus_set()
                return
            relation_1 = relationship1.get().strip().title()
            if not relation_1:
                messagebox_error('1st Emergency Contact Relationship')
                relationship1.focus_set()
                return
            full_name_2 = full_name2.get().strip().title()
            full_address_2 = full_address2.get().strip().title()
            contact_2 = phone2.get().strip()
            relation_2 = relationship2.get().strip().title()

            tree_data = []

            for item_id in treeview.get_children():
                values = treeview.item(item_id, 'values')
                tree_data.append({
                    "deduction_type": values[0],
                    "amount": values[1]
                })

            submit_form.configure(state='disabled')

            data = {
                "company": company,
                "first_name": first_name,
                "last_name": last_name,
                "work_address": work_address,
                "address_1": address_1,
                "address_2": address_2,
                "contact_no": contact_no,
                "city_address": city_address,
                "postcode_address": postcode_address,
                "email_address": email_address,
                "dbs_check": dbs_check,
                "driving_licence": driving_licence,
                "licence_expire_date": licence_expire_date,
                "date_of_birth": date_of_birth,
                "payment_type": payment_type,
                "stop_price": stop_price,
                "standard_price": standard_price,
                "variable_stop_from": variable_stop_from,
                "variable_price_from": variable_price_from,
                "variable_stop_to": variable_stop_to,
                "variable_price_to": variable_price_to,
                "day_price": day_price,
                "bank": bank,
                "name": name,
                "account": account,
                "bank_sort_code": bank_sort_code,
                "ref": ref,
                "bonus": str(bonus),
                "bonus_after_stop": str(bonus_after_stop),
                "stop_no": stop_no,
                "bonus_price": bonus_price,
                "completed_education": completed_education,
                "university": university,
                "date_graduated": date_graduated,
                "full_name_1": full_name_1,
                "full_address_1": full_address_1,
                "contact_1": contact_1,
                "relation_1": relation_1,
                "full_name_2": full_name_2,
                "full_address_2": full_address_2,
                "contact_2": contact_2,
                "relation_2": relation_2,
                "tree_data": json.dumps(tree_data),
                "csp": get_company
            }

            data["doc_1_type"] = doc_1_var.get()
            data["doc_2_type"] = doc_2_var.get()
            data["doc_3_type"] = doc_3_var.get()
            data["doc_4_type"] = doc_4_var.get()

            with ExitStack() as stack:
                files = []

                for slot_key, file_path in selected_docs.items():
                    file = stack.enter_context(open(file_path, "rb"))

                    files.append((slot_key, (os.path.basename(file_path), file)))

                response = requests.post(
                    "https://courier-control.onrender.com/add_driver",
                    data = data,
                    files = files,
                    timeout=60
                )

                response.raise_for_status()

                response_data = response.json()

                if response_data.get("status") == "success":
                    messagebox.showinfo("Success", response_data.get("message", "Driver information processed successfully"))
                    companyList_var.set('Select Company')
                    fName.delete(0, 'end')
                    lName.delete(0, 'end')
                    workAddress_var.set('Select Work Address')
                    address1.delete(0, 'end')
                    address2.delete(0, 'end')
                    contact.delete(0, 'end')
                    city.delete(0, 'end')
                    postcode.delete(0, 'end')
                    email.delete(0, 'end')
                    dbsChecks_var.set('DBS Checks')
                    licence_no.delete(0, 'end')
                    expire_date.delete(0, 'end')
                    dob.delete(0, 'end')
                    payment_var.set('Payment Type')
                    stop_rate_var.set('Stop Rate Type')
                    standard_rate.delete(0, 'end')
                    variable_rate_from.delete(0, 'end')
                    variable_rate_price.delete(0, 'end')
                    after_variable.delete(0, 'end')
                    after_variable_price.delete(0, 'end')
                    other_rate.delete(0, 'end')
                    bank_name.delete(0, 'end')
                    full_name.delete(0, 'end')
                    account_no.delete(0, 'end')
                    sort_code.delete(0, 'end')
                    reference.delete(0, 'end')
                    auto_bonus_var.set(0)
                    after_stop_var.set(0)
                    no_stop.delete(0, 'end')
                    bonus_amount.delete(0, 'end')
                    education_level.delete(0, 'end')
                    college.delete(0, 'end')
                    graduation_date.delete(0, 'end')
                    full_name1.delete(0, 'end')
                    full_address1.delete(0, 'end')
                    phone1.delete(0, 'end')
                    relationship1.delete(0, 'end')
                    full_name2.delete(0, 'end')
                    full_address2.delete(0, 'end')
                    phone2.delete(0, 'end')
                    relationship2.delete(0, 'end')

                    for item in treeview.get_children():
                        treeview.delete(item)

                    doc_1_var.set(PLACEHOLDER)
                    doc_2_var.set(PLACEHOLDER)
                    doc_3_var.set(PLACEHOLDER)
                    doc_4_var.set(PLACEHOLDER)
                    docs_1.delete(0, 'end')
                    docs_2.delete(0, 'end')
                    docs_3.delete(0, 'end')
                    docs_4.delete(0, 'end')

                    selected_docs.clear()

                    submit_form.configure(state='normal')

                    companyList.focus_set()

                elif response_data.get("status") == "error":
                    messagebox.showerror("Error", response_data.get("message", "An error occurred while processing driver information. Please try again or contact app owner at j.mohamedjasim@outlook.com"))
                    submit_form.configure(state='normal')
                    return
                
        def cant_find(event=None):
            cant = ct.CTkToplevel(root)
            cant.title('Create Driver Work Details')
            cant.geometry("500x300")
            cant.grab_set()
            cant.transient(root)
            cant.focus_set()

            def add_to_root():
                get_company = company_name.get().title().strip()
                full_addresses = full_address.get().title().strip()

                if not get_company or not full_addresses:
                    messagebox.showerror('Error', 'Please enter company name the driver intended to add and the full address he will be working.')
                    return

                companyList_var.set(get_company)
                workAddress_var.set(full_addresses)

                cant.destroy()

            company_name = ct.CTkEntry(cant, placeholder_text='Enter Company Name', width=360)
            company_name.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

            full_address = ct.CTkEntry(cant, placeholder_text='Enter Full Address', width=360)
            full_address.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

            add_to_root_button = ct.CTkButton(cant, text='Add', command=add_to_root)
            add_to_root_button.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')

        frame_for_personal = ct.CTkScrollableFrame(frame2, label_text='Personal Details')
        frame_for_personal.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        frame_for_personal._scrollbar.grid_forget()

        companyList_var = ct.StringVar(value='Select Company') #function to make on this to get all the company name that they serve.
        companyList = ct.CTkComboBox(frame_for_personal, width=180, variable=companyList_var, values=[], state='readonly')
        companyList.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        fName = ct.CTkEntry(frame_for_personal, placeholder_text='First Name', width=250)
        fName.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

        lName = ct.CTkEntry(frame_for_personal, placeholder_text='Last Name', width=250)
        lName.grid(row=0, column=2, padx=(10,0), pady=(10,0), sticky='w')

        workAddress_var = ct.StringVar(value='Select Work Address') #function to make on this to get all the work address that they serve.
        workAddress = ct.CTkComboBox(frame_for_personal, width=360, variable=workAddress_var, values=[],  state='readonly')
        workAddress.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w', columnspan=2)

        cant_find_company = ct.CTkLabel(frame_for_personal, text="Can't find the comapny the driver working for?", font=('Helvatica', 16, 'italic'), text_color='green', cursor='hand2')
        cant_find_company.grid(row=1, column=1, columnspan=2, sticky='e', padx=(5,10), pady=(10,0))
        cant_find_company.bind('<Button-1>', cant_find)

        address1 = ct.CTkEntry(frame_for_personal, placeholder_text='Address 1', width=300)
        address1.grid(row=2, column=0, columnspan=2, padx=(10,0), pady=(10,0), sticky='w')

        address2 = ct.CTkEntry(frame_for_personal, placeholder_text='Address 2', width=300)
        address2.grid(row=3, column=0, columnspan=2, padx=(10,0), pady=(10,0), sticky='w')

        contact = ct.CTkEntry(frame_for_personal, placeholder_text='Contact Number', width=250)
        contact.grid(row=4, column=0, padx=(10,0), pady=(10,0), sticky='w')
        contact.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))

        city = ct.CTkEntry(frame_for_personal, placeholder_text='City', width=250)
        city.grid(row=2, column=2, padx=(10,0), pady=(10,0), sticky='w')

        postcode = ct.CTkEntry(frame_for_personal, placeholder_text='Postcode', width=250)
        postcode.grid(row=3, column=2, padx=(10,0), pady=(10,0), sticky='w')

        email = ct.CTkEntry(frame_for_personal, placeholder_text='Email', width=250)
        email.grid(row=4, column=2, padx=(10,0), pady=(10,0), sticky='w')

        licence_check = ct.CTkScrollableFrame(frame2, label_text='Licence Details')
        licence_check.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        licence_check._scrollbar.grid_remove()

        dbsChecks_var = ct.StringVar(value='DBS Checks')
        dbsChecks = ct.CTkComboBox(licence_check, width=150, variable=dbsChecks_var, values=['Yes', 'No', 'N/A'], state='readonly')
        dbsChecks.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        licence_no = ct.CTkEntry(licence_check, placeholder_text='Driving Licence', width=300)
        licence_no.grid(row=0, column=1, columnspan=2, pady=(10,0), padx=(10,0), sticky='w')

        expire_date = ct.CTkEntry(licence_check, placeholder_text='Expiry Date YYYY-MM-DD', width=200)
        expire_date.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w', columnspan=2)
        expire_date.configure(validate="key", validatecommand=(expire_date.register(allow_date_chars), "%P"))
        expire_date.bind("<KeyRelease>", lambda event, entry=expire_date: format_date(event, entry))

        dob = ct.CTkEntry(licence_check, placeholder_text='Date of Birth YYYY-MM-DD', width=200)
        dob.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='e', columnspan=2)
        dob.configure(validate="key", validatecommand=(dob.register(allow_date_chars), "%P"))
        dob.bind("<KeyRelease>", lambda event, entry=dob: format_date(event, entry))

        work_details = ct.CTkScrollableFrame(frame2, label_text='Work Details')
        work_details.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        work_details._scrollbar.grid_remove()

        def payment_def(selected_value=None):#apply logic to get the payment details
            payment_type = selected_value if selected_value is not None else payment_var.get()

            if payment_type == 'Stop Rate':
                stop_rate.grid()
                other_rate.grid_remove()
            else:
                stop_rate.grid_remove()
                variable_rate_from.grid_remove()
                variable_rate_price.grid_remove()
                after_variable.grid_remove()
                after_variable_price.grid_remove()
                other_rate.grid()
        
        def payment_detail_def(selected_value=None):#apply logic to get the payment details
            stop_rate_type = selected_value if selected_value is not None else stop_rate_var.get()

            if stop_rate_type == 'Standard':
                other_rate.grid_remove()
                variable_rate_from.grid_remove()
                variable_rate_price.grid_remove()
                after_variable.grid_remove()
                after_variable_price.grid_remove()
                standard_rate.grid()
            else:
                standard_rate.grid_remove()
                variable_rate_from.grid()
                variable_rate_price.grid()
                after_variable.grid()
                after_variable_price.grid()

        payment_var = ct.StringVar(value='Payment Type')
        payment = ct.CTkComboBox(work_details, width=150, variable=payment_var, values=['Stop Rate', 'Day Rate'], state='readonly', command=payment_def)
        payment.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        stop_rate_var = ct.StringVar(value='Stop Rate Type')
        stop_rate = ct.CTkComboBox(work_details, width=150, variable=stop_rate_var, values=['Standard', 'Variable'], state='readonly', command=payment_detail_def)
        stop_rate.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
        stop_rate.grid_remove()

        other_rate = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
        other_rate.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
        other_rate.grid_remove()
        other_rate.configure(validate="key", validatecommand=(other_rate.register(allow_decimal), "%P"))

        standard_rate = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
        standard_rate.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
        standard_rate.grid_remove()
        standard_rate.configure(validate="key", validatecommand=(standard_rate.register(allow_decimal), "%P"))

        variable_rate_from = ct.CTkEntry(work_details, placeholder_text='From Stop', width=100)
        variable_rate_from.grid(row=2, column=1, padx=(10,0), pady=(10,0), sticky='w')
        variable_rate_from.grid_remove()
        variable_rate_from.configure(validate="key", validatecommand=(variable_rate_from.register(allow_numbers_only), "%P"))

        variable_rate_price = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
        variable_rate_price.grid(row=2, column=2, padx=(10,0), pady=(10,0), sticky='w')
        variable_rate_price.grid_remove()
        variable_rate_price.configure(validate="key", validatecommand=(variable_rate_price.register(allow_decimal), "%P"))

        after_variable = ct.CTkEntry(work_details, placeholder_text='After Stop', width=100)
        after_variable.grid(row=2, column=3, padx=(10,0), pady=(10,0), sticky='w')
        after_variable.grid_remove()
        after_variable.configure(validate="key", validatecommand=(after_variable.register(allow_numbers_only), "%P"))

        after_variable_price = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
        after_variable_price.grid(row=2, column=4, padx=(10,0), pady=(10,0), sticky='w')
        after_variable_price.grid_remove()
        after_variable_price.configure(validate="key", validatecommand=(after_variable_price.register(allow_decimal), "%P"))

        payment_card = ct.CTkScrollableFrame(frame2, label_text='Payment Card Details')
        payment_card.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        payment_card._scrollbar.grid_remove()

        bank_name = ct.CTkEntry(payment_card, placeholder_text='Bank Name', width=300)
        bank_name.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        full_name = ct.CTkEntry(payment_card, placeholder_text='Full Name', width=300)
        full_name.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

        account_no = ct.CTkEntry(payment_card, placeholder_text='Account Number', width=300)
        account_no.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')
        account_no.configure(validate="key", validatecommand=(account_no.register(allow_numbers_only), "%P"))

        def allow_sort_code_chars(P):
            if len(P) > 8:
                return False
            return all(ch.isdigit() or ch == "-" for ch in P)


        def format_sort_code(event=None):
            # Skip auto-dashing when pressing Backspace or Delete so erasing works naturally
            if event and event.keysym in ("BackSpace", "Delete"):
                return

            raw = sort_code.get().replace("-", "")[:6]
            digits_only = "".join(ch for ch in raw if ch.isdigit())

            parts = [digits_only[i : i + 2] for i in range(0, len(digits_only), 2)]
            formatted = "-".join(parts)

            if sort_code.get() != formatted:
                sort_code.delete(0, "end")
                sort_code.insert(0, formatted)
                sort_code.icursor("end")

        sort_code = ct.CTkEntry(payment_card, placeholder_text='Sort Code', width=100)
        sort_code.grid(row=1, column=2, padx=(10,0), pady=(10,0), sticky='w')
        sort_code.configure(
            validate="key",
            validatecommand=(sort_code.register(allow_sort_code_chars), "%P"),
        )
        sort_code.bind("<KeyRelease>", format_sort_code)

        reference = ct.CTkEntry(payment_card, placeholder_text='Reference', width=300)
        reference.grid(row=4, column=0, padx=(10,0), pady=(10,0), sticky='w')

        bonus = ct.CTkScrollableFrame(frame2, label_text='Bonus Details')
        bonus.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        bonus._scrollbar.grid_remove()

        def auto_bonus_toggle():
            if auto_bonus_var.get() == 1:
                after_stop.grid()
                bonus_amount.grid()
            else:
                after_stop.grid_remove()
                no_stop.grid_remove()
                bonus_amount.grid_remove()

        def after_stop_toggle():
            if after_stop_var.get() == 1:
                no_stop.grid()
                bonus_amount.grid()
            else:
                no_stop.grid_remove()

        auto_bonus_var = ct.IntVar(value=0)
        auto_bonus = ct.CTkCheckBox(bonus, text='Auto Bonus', variable=auto_bonus_var, command=auto_bonus_toggle)
        auto_bonus.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        after_stop_var = ct.IntVar(value=0)
        after_stop = ct.CTkCheckBox(bonus, text='Add Bonus After Certain Stop', variable=after_stop_var, command=after_stop_toggle)
        after_stop.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
        after_stop.grid_remove()

        no_stop = ct.CTkEntry(bonus, placeholder_text='No Of Stop', width=100)
        no_stop.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
        no_stop.grid_remove()
        no_stop.configure(validate="key", validatecommand=(no_stop.register(allow_numbers_only), "%P"))

        bonus_amount = ct.CTkEntry(bonus, placeholder_text='Bonus Amount', width=100)
        bonus_amount.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='e')
        bonus_amount.grid_remove()
        bonus_amount.configure(validate="key", validatecommand=(bonus_amount.register(allow_decimal), "%P"))

        education = ct.CTkScrollableFrame(frame2, label_text='Education')
        education.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        education._scrollbar.grid_remove()

        education_level = ct.CTkEntry(education, placeholder_text='Level of Education Completed', width=300)
        education_level.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        college = ct.CTkEntry(education, placeholder_text='College/University Attended', width=300)
        college.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

        graduation_date = ct.CTkEntry(education, placeholder_text='Graduation Date YYYY-MM-DD', width=210)
        graduation_date.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
        graduation_date.configure(validate="key", validatecommand=(graduation_date.register(allow_date_chars), "%P"))
        graduation_date.bind("<KeyRelease>", lambda event, entry=graduation_date: format_date(event, entry))

        emergency = ct.CTkScrollableFrame(frame2, label_text='Emergency Contact')
        emergency.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        emergency._scrollbar.grid_remove()

        contact_1 = ct.CTkFrame(emergency)
        contact_1.pack(side='left', padx=5, pady=5)

        full_name1 = ct.CTkEntry(contact_1, placeholder_text='Full Name', width=300)
        full_name1.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        full_address1 = ct.CTkEntry(contact_1, placeholder_text='Full Address', width=300)
        full_address1.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

        phone1 = ct.CTkEntry(contact_1, placeholder_text='Phone number', width=300)
        phone1.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
        phone1.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))

        relationship1 = ct.CTkEntry(contact_1, placeholder_text='Relation to Employee', width=300)
        relationship1.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')

        contact_2 = ct.CTkFrame(emergency)
        contact_2.pack(side='left', padx=5, pady=5)

        full_name2 = ct.CTkEntry(contact_2, placeholder_text='Full Name', width=300)
        full_name2.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        full_address2 = ct.CTkEntry(contact_2, placeholder_text='Full Address', width=300)
        full_address2.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

        phone2 = ct.CTkEntry(contact_2, placeholder_text='Phone number', width=300)
        phone2.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
        phone2.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))

        relationship2 = ct.CTkEntry(contact_2, placeholder_text='Relation to Employee', width=300)
        relationship2.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')

        docs_to_upload = ct.CTkScrollableFrame(frame2, label_text='Upload Documents')
        docs_to_upload.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        docs_to_upload._scrollbar.grid_remove()

        doc_1_var = ct.StringVar(value='Select a Document')
        doc_1 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_1_var, state='readonly')
        doc_1.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        docs_1 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
        docs_1.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

        doc_2_var = ct.StringVar(value='Select a Document')
        doc_2 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_2_var, state='readonly')
        doc_2.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

        docs_2 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
        docs_2.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')

        doc_3_var = ct.StringVar(value='Select a Document')
        doc_3 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_3_var, state='readonly')
        doc_3.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')

        docs_3 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
        docs_3.grid(row=2, column=1, padx=(10,0), pady=(10,0), sticky='w')

        doc_4_var = ct.StringVar(value='Select a Document')
        doc_4 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_4_var, state='readonly')
        doc_4.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')

        docs_4 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
        docs_4.grid(row=3, column=1, padx=(10,0), pady=(10,0), sticky='w')

        doc_rows = [
            ("doc_1", doc_1_var, docs_1),
            ("doc_2", doc_2_var, docs_2),
            ("doc_3", doc_3_var, docs_3),
            ("doc_4", doc_4_var, docs_4),
        ]

        for slot_key, var, entry in doc_rows:
            entry.bind("<Button-1>", lambda e, k=slot_key, v=var, ent=entry: get_docs(k, v.get(), ent, e))

        deduction = ct.CTkScrollableFrame(frame2, label_text='Deductions Reoccurance', height=500)
        deduction.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        deduction._scrollbar.grid_remove()

        treeview_frame = ct.CTkFrame(deduction)
        treeview_frame.pack(side='top', pady=(10,0), expand=True, fill='y')

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            borderwidth=0,
            rowheight=28,
        )
        style.configure(
            "Treeview.Heading",
            background="#1f1f1f",
            foreground="white",
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", "#060606")])

        columns= ('deduction', 'cost')

        treeview = ttk.Treeview(treeview_frame, columns=columns, show='headings')
        treeview.pack(fill='both', expand=True)

        treeview.heading("deduction", text="Deduction")
        treeview.heading("cost", text="Cost")

        frame_action = ct.CTkFrame(deduction)
        frame_action.pack(side='top', expand=True, fill='y')

        def delete_row():
            selection_item = treeview.selection()

            if not selection_item:
                messagebox.showerror('Error', 'No item is selected.', icon='error')
                return

            treeview.delete(selection_item)

        def add_row():
            deductionList = deduction_list.get()
            price = deduction_price.get()

            if deductionList == 'Select Reoccurance Value' or not price:
                messagebox.showerror('Error', 'Please select reoccurance value or price')
            
            treeview.insert("", "end", values=(deductionList, price))

        delete = ct.CTkButton(frame_action, text='Delete', command=delete_row)
        delete.pack(side='left', padx=(10,0), pady=(10,0))

        frame_values = ct.CTkFrame(deduction)
        frame_values.pack(side='top', expand=True, fill='y')

        deduction_values = ['Van', 'PCN', 'Fuel', 'Insurance', 'Damage', 'Repair', 'Late Return', 'Tolls', 'Damaged Parcel Claims', 'Device Lost / Damaged Uniform', 'Admin / Accounting / Platform', 'Cash Advance / Loans']

        deduction_var = ct.StringVar(value='Select Reoccurance Value')
        deduction_list = ct.CTkComboBox(frame_values, values=deduction_values, variable=deduction_var, width=300, state='readonly')
        deduction_list.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        deduction_price = ct.CTkEntry(frame_values, placeholder_text='Enter Amount')
        deduction_price.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')
        deduction_price.configure(validate="key", validatecommand=(deduction_price.register(allow_decimal), "%P"))

        add_button = ct.CTkButton(frame_values, text='Add', command=add_row)
        add_button.grid(row=0, column=2, padx=(10,0), pady=(10,0), sticky='w')

        information = ct.CTkLabel(frame_values, text="Only use this option if the deduction needs to be reoccured everytime when you pay the wages.", text_color='green', font=("Helvatica", 16, "italic"))
        information.grid(row=1, column=0, columnspan=3, padx=(10,0), pady=(10,0))

        submit_form = ct.CTkButton(deduction, text='Submit Form', command=submit_form_func)
        submit_form.pack(side='right', padx=130, pady=50)

    def add_datas(event=None):

        clear_widgets("add data")

        def plan_toplevel():
            plan = ct.CTkToplevel(root)
            plan.title('Driver Plan')
            plan.geometry('1400x200')
            plan.transient(root)
            plan.grab_set()
            plan.focus_set()

            def get_company_workdetails():
                try:
                    response = requests.post(
                        "https://courier-control.onrender.com/req_dvr_work",
                        data={
                            "csp": company,
                        },
                        timeout=60,
                    )

                    response.raise_for_status()
                    data = response.json()

                    full_names = data.get("full_names", [])
                    work_addresses = data.get("work_address", [])
                    date_list = data.get("date", [])

                    person_work.configure(values=full_names)
                    work_address.configure(values=work_addresses)
                    today_from.configure(values=date_list)

                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Error retrieving driver details: {e}", icon="error")

            def get_today_from_yesterday():
                day_name = today.strftime("%A")
                if day_name == "Monday":
                    get_day = messagebox.askyesno("Question", "Today is Monday. Would you like to plan from Sunday?", icon="question")
                    if get_day:
                        day = "Sunday"
                    else:
                        get_day1 = messagebox.askyesno("Question", "Would you like to plan from Saturday", icon="question")
                        if get_day1:
                            day = "Saturday"
                        else:
                            get_day2 = messagebox.askyesno("Question", "Would you like to plan from Friday", icon="question")
                            if get_day2:
                                day = "Friday"
                else:
                    messagebox.showwarning('Warning', 'Today is Monday. You cannot plan it from any other date apart from Sunday, Saturday, or Friday')
                    return

                day = "Yesterday"
                
                get_work_address = work_address_top.get()
                if get_work_address == "Select Work Address":
                    messagebox.showinfo("Information", "Please select the work address from the drop down menu below to create plan for that depot", icon="info")
                    return
                try:
                    today_plan.configure(state='disabled')
                    response = requests.post(
                        "https://courier-control.onrender.com/create_plan_from_yesterday",
                        data={
                            "csp": company,
                            "address": get_work_address,
                            "day": day,
                        },
                        timeout=60,
                    )

                    response.raise_for_status()
                    if response.status_code == 500:
                        messagebox.showerror("Error", "Internal sever error", icon="error")
                        return
                    elif response.status_code == 200:
                        messagebox.showerror("Error", "Could not create route for today from yesterday data.\n\nPlease try again later by today or check your internet connection.\n\nIf still same message apprears, please contact app owner at j.mohamedjasim@outlook.com", icon="info")
                        return
                    elif response.status_code == 200:
                        messagebox.showinfo("Success", "Today plan has been created from yesterday.", icon="info")
                        plan.destroy()
                        return
                    elif response.status_code == 409:
                        messagebox.showwarning("Warning", "The date you have requested for already exist. Do not click so many times to avoid duplicating the data.")
                        return
                    today_plan.configure(state='normal')
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Error retrieving information: {e}", icon="error")
                    today_plan.configure(state='normal')

            def tomorrow_plan_from_today():
                day_name = today.strftime("%A")

                if day_name == "Friday":
                    get_day = messagebox.askyesno("Question", "Today is Friday, Would you like to plan day for Saturday?", icon="question")
                    if get_day:
                        day = "Saturday"
                    else:
                        get_day1 = messagebox.askyesno("Question", "Would you then plan day for Sunday?", icon="question")
                        if get_day1:
                            day = "Sunday"
                        else:
                            get_day2 = messagebox.askyesno("Question", "Would you then plan day for Monday?", icon="question")
                            if get_day2:
                                day = "Monday"
                            else:
                                get_day3 = messagebox.askyesno("Question", "Would you then plan day for Tuesday?", icon="question")
                                if get_day3:
                                    day = "Tuesday"
                                else:
                                    messagebox.showerror("Error", "Today is Friday. You cannot plan it from any other date apart from Saturday, Sunday, Monday, or Tuesday", icon="error")
                                    return

                day = "Tomorrow"

                get_work_address = work_address_top.get()
                if get_work_address == "Select Work Address":
                    messagebox.showinfo("Information", "Please select the work address from the drop down menu below to create plan for that depot", icon="info")
                    return

                try:
                    tomorrow_plan.configure(state='disabled')
                    response = requests.post(
                        "https://courier-control.onrender.com/create_plan_from_today",
                        data={
                            "csp": company,
                            "address": get_work_address,
                            "day": day,
                        },
                        timeout=60,
                    )

                    response.raise_for_status()
                    if response.status_code == 500:
                        messagebox.showerror("Error", "Internal sever error", icon="error")
                        return
                    elif response.status_code == 200:
                        messagebox.showerror("Error", "Could not create route for today from yesterday data.\n\nPlease try again later by today or check your internet connection.\n\nIf still same message apprears, please contact app owner at j.mohamedjasim@outlook.com", icon="info")
                        return
                    elif response.status_code == 200:
                        messagebox.showinfo("Success", "Today plan has been created from yesterday.", icon="info")
                        plan.destroy()
                        return
                    elif response.status_code == 409:
                        messagebox.showwarning("Warning", "The date you have requested for already exist. Do not click so many times to avoid duplicating the data.")
                        return
                    tomorrow_plan.configure(state='normal')
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Error retrieving information: {e}", icon="error")
                    tomorrow_plan.configure(state='normal')

            def create_plan_custom_dates():
                from_date = today_from_var.get()
                to_date = to_var.get()
                get_work_address = work_address_top.get()

                if from_date == 'Plan From This Date' or to_date == 'Plan From This Date' or get_work_address == 'Select Work Address':
                    messagebox.showerror('Error', 'Please select valid date from and to and valid work address', icon="error")
                    return

                try:
                    today_from.configure(status='disabled')
                    to_anotherday.configure(status='disabled')
                    plan_button.configure(status='disabled')

                    response = requests.post(
                        "https://courier-control.onrender.com/plan_custom_dates",
                        data={
                            "csp": company,
                            "address": get_work_address,
                            "from_date": from_date,
                            "to_date": to_date,
                        },
                        timeout=60,
                    )

                    response.raise_for_status()
                    if response.status_code == 500:
                        messagebox.showerror("Error", "Internal sever error", icon="error")
                        return
                    elif response.status_code == 200:
                        messagebox.showerror("Error", "Could not create route for today from yesterday data.\n\nPlease try again later by today or check your internet connection.\n\nIf still same message apprears, please contact app owner at j.mohamedjasim@outlook.com", icon="info")
                        return
                    elif response.status_code == 200:
                        messagebox.showinfo("Success", "Today plan has been created from yesterday.", icon="info")
                        plan.destroy()
                        return
                    elif response.status_code == 409:
                        messagebox.showwarning("Warning", "The date you have requested for already exist. Do not click so many times to avoid duplicating the data.")
                        return
                    today_from.configure(status='normal')
                    to_anotherday.configure(status='normal')
                    plan_button.configure(status='normal')
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Error retrieving information: {e}", icon="error")
                    today_from.configure(status='normal')
                    to_anotherday.configure(status='normal')
                    plan_button.configure(status='normal')

            def add_individual_driver():
                date_work = date_work_var.get()
                person_work = person_work_var.get()
                get_work_address = work_address_top.get()

                full_name, driver_id = person_work.rsplit(" (", 1)
                driver_id = driver_id.rsplit(")")

                if date_work == 'Select Date Of Work' or person_work == 'Select Driver' or get_work_address == 'Select Work Address':
                    messagebox.showerror("Error", "Please select valid option for driver work date, driver name, and work address.")
                    return

                try:
                    insert_person.configure(state='disabled')

                    response = requests.post(
                        "https://courier-control.onrender.com/plan_individual_driver",
                        data={
                            "csp": company,
                            "address": get_work_address,
                            "date_work": date_work,
                            "person_work": person_work,
                            "driver_id": driver_id,
                        },
                        timeout=60,
                    )

                    response.raise_for_status()
                    if response.status_code == 500:
                        messagebox.showerror("Error", "Internal sever error", icon="error")
                        return
                    elif response.status_code == 200:
                        messagebox.showerror("Error", "Could not create route for today from yesterday data.\n\nPlease try again later by today or check your internet connection.\n\nIf still same message apprears, please contact app owner at j.mohamedjasim@outlook.com", icon="info")
                        return
                    elif response.status_code == 200:
                        messagebox.showinfo("Success", "Today plan has been created from yesterday.", icon="info")
                        plan.destroy()
                        return
                    elif response.status_code == 409:
                        messagebox.showwarning("Warning", "The date you have requested for already exist. Do not click so many times to avoid duplicating the data.")
                        return
                    insert_person.configure(status='normal')
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Error retrieving information: {e}", icon="error")
                    insert_person.configure(status='normal')


            today_plan = ct.CTkButton(plan, text='Plan Today From Yesterday', command=get_today_from_yesterday)
            today_plan.grid(row=0, column=0, padx=10, pady=10)

            tomorrow_plan = ct.CTkButton(plan, text='Plan Tomorrow From Today', command=tomorrow_plan_from_today)
            tomorrow_plan.grid(row=0, column=1, padx=10, pady=10, sticky='w')

            today_from_var = ct.StringVar(value='Plan From This Date')
            today_from = ct.CTkComboBox(plan, values=[], variable=today_from_var, state='readonly', width=190)
            today_from.grid(row=1, column=0, padx=10, pady=10)

            to_var = ct.StringVar(value='To This Date')
            to_anotherday = ct.CTkComboBox(plan, values=next_15_days, variable=to_var, state='readonly', width=190)
            to_anotherday.grid(row=1, column=1, padx=10, pady=10, sticky='w')

            plan_button = ct.CTkButton(plan, text="Create Plan", command=create_plan_custom_dates)
            plan_button.grid(row=1, column=1, padx=10, pady=10, sticky='e')

            date_work_var = ct.StringVar(value='Select Date Of Work')
            date_work = ct.CTkComboBox(plan, values=next_15_days, variable=date_work_var, state='readonly', width=210)
            date_work.grid(row=2, column=0, padx=10, pady=10, sticky='w')

            person_work_var = ct.StringVar(value='Select Driver')
            person_work = ct.CTkComboBox(plan, values=[], variable=person_work_var, state='readonly', width=550)
            person_work.grid(row=2, column=1, padx=10, pady=10, sticky='w')

            work_address_top = ct.StringVar(value='Select Work Address')
            work_address = ct.CTkComboBox(plan, values=[], variable=work_address_top, state='readonly', width=550)
            work_address.grid(row=2, column=2, padx=10, pady=10, sticky='w')

            insert_person = ct.CTkButton(plan, text='Insert', command=add_individual_driver)
            insert_person.grid(row=3, column=2, padx=10, pady=10, sticky='e')

            get_company_workdetails()

        def get_csp():
            try:
                response = requests.post(
                    "https://courier-control.onrender.com/req_dvr_work",
                    data={
                        "csp": company,
                    },
                    timeout=60,
                )

                response.raise_for_status()
                data = response.json()

                company_list = data.get("company", [])

                company_select.configure(values=company_list)

            except requests.exceptions.RequestException as e:
                messagebox.showerror("Error", f"Error retrieving driver details: {e}", icon="error")

        def search_all_drivers():
            get_company = company_select_var.get()
            search_button.configure(text="Loading...")
            try:
                response = requests.post(
                    "https://courier-control.onrender.com/insert_drivers_treeview2",
                    data={
                        "csp": company,
                        "company": get_company,
                    },
                )

                response.raise_for_status()
                if response.status_code == 400:
                    messagebox.showerror("Error", "No data transmitted to the server.")
                    return
                elif response.status_code == 404:
                    messagebox.showerror("Error", "No data available for the searching criteria")
                    return
                elif response.status_code == 500:
                    messagebox.showerror("Database Error", "Error while processing your data. Please try again.")
                    return
                elif response.status_code == 200:
                    data = response.json()

                    drivers = data.get("drivers", [])

                    for item in treeview2.get_children():
                        treeview2.delete(item)

                    for driver in drivers:
                        treeview2.insert("", "end",iid=str(driver["id"]),
                                         values=(
                                             driver["first_name"],
                                             driver["last_name"],
                                             driver["work_address"],
                                             driver["stop"],
                                             driver["wages"],
                                             driver["bonus"],
                                             driver["deduction"],
                                             driver["status"]
                                         ))
            except requests.exceptions.RequestException as e:
                messagebox.showerror("Error", f"Error retrieving drivers: {e}", icon="error")
            except (ValueError, KeyboardInterrupt) as e:
                messagebox.showerror("Error", f"Invalid driver data received: {e}", icon="error")
            finally:
                search_button.configure(text="Search")

        def search_drivers_in_thread():
            threading.Thread(target=search_all_drivers, daemon=True).start()
                    

        def remove_drivers():
            selections = treeview2.selection()

            if selections:
                caseId = selections[0]

                response = requests.post(
                    "https://courier-control.onrender.com/remove_driver",
                    data={
                        "id": caseId,
                    },
                )
                response.raise_for_status()

                if response.status_code == 200:
                    messagebox.showinfo("Success", f"The driver has been removed successfully.")

                    treeview2.delete(caseId)

                elif response.status_code == 400:
                    messagebox.showinfo("Error", "The data is not transmitted to the server.")
                    return

        def driver_full_detail(event=None):
            selected = treeview2.selection()
            if selected:
                caseID = selected[0]
            else:
                return
            full_detail = ct.CTkToplevel(root)
            full_detail.title("Driver Full Details")
            full_detail.geometry("900x900")
            full_detail.grab_set()
            full_detail.transient(root)
            full_detail.focus_set()

            def search_driver_details(event=None):
                ids = driver_id.get().strip()

                try:
                    num_id = int(ids)
                except ValueError as e:
                    messagebox.showerror("Error", f"Please enter driver ID number\n\n{e}")
                    return
                try:
                    response = requests.post(
                        "https://courier-control.onrender.com/get_driver_details",
                        data = {"id": num_id},
                        timeout=60,
                    )

                    response.raise_for_status()
                    if response.status_code == 200:
                        data = response.json()

                        payment_type = data.get("payment_type")
                        if payment_type.title() == "Stop Rate":
                            payment.set(payment_type)
                            stop_rate_type = data.get("stop_rate_type")
                            if stop_rate_type == "Standard":
                                stop_rate.set(stop_rate_type)
                                get_standard_rate = data.get("standard_rate")
                                standard_rate.delete(0, 'end')
                                standard_rate.insert(0, str(get_standard_rate) if get_standard_rate is not None else "")
                            elif stop_rate_type == "Variable":
                                v_stop_from = data.get("variable_stop_from")
                                v_price_from = data.get("variable_price_from")
                                v_stop_to = data.get("variable_stop_to")
                                v_price_to = data.get("variable_price_to")

                                variable_rate_from.delete(0, "end")
                                variable_rate_price.delete(0, "end")
                                after_variable.delete(0, "end")
                                after_variable_price.delete(0, "end")
                                variable_rate_from.insert(0, str(v_stop_from) if v_stop_from is not None else "")
                                variable_rate_price.insert(0, str(v_price_from) if v_price_from is not None else "")
                                after_variable.insert(0, str(v_stop_to) if v_stop_to is not None else "")
                                after_variable.insert(0, str(v_price_to) if v_price_to is not None else "")
                        elif payment_type.title() == "Day Rate":
                            payment.set(payment_type)
                            day_rate = data.get("day_rate")
                            other_rate.delete(0, "end")
                            other_rate.insert(0, str(day_rate) if day_rate is not None else "")

                        payment_def()
                        payment_detail_def()

                        bonus_intVar = data.get("bonus")
                        if bonus_intVar == "1":
                            auto_bonus_var.set(1)
                            get_bonus_amount = data.get("bonus_price")
                            bonus_amount.delete(0, "end")
                            bonus_amount.insert(0, str(get_bonus_amount) if get_bonus_amount is not None else "")
                            after_bonus_stop = data.get("bonus_after_stop")
                            if after_bonus_stop == "1":
                                after_stop_var.set(1)
                                get_no_stop = data.get("stop_no")
                                no_stop.delete(0, "end")
                                no_stop.insert(0, str(get_no_stop) if get_no_stop is not None else "")
                            else:
                                after_stop.set(0)
                        else:
                            auto_bonus.set(0)
                            bonus_amount.delete(0, "end")
                            no_stop.delete(0, "end")
                        
                        auto_bonus_toggle()
                        after_stop_toggle()

                        get_deduction = data.get("deduction", [])
                        if get_deduction:
                            for item in treeview3.get_children():
                                treeview3.delete(item)
                            for item in get_deduction:
                                deduction_type = item.get("deduction_type", "")
                                amount = item.get("amount", "0.00")

                                treeview3.insert("", "end", values=(deduction_type, amount))

                        f_name = data.get("first_name")
                        if f_name:
                            fName.delete(0, "end")
                            fName.insert(0, f_name or "")
                        l_name = data.get("last_name")
                        if l_name:
                            lName.delete(0, "end")
                            lName.insert(0, l_name or "")
                        address_1 = data.get("address_1")
                        if address_1:
                            address1.delete(0, "end")
                            address1.insert(0, address_1 or "")
                        address_2 = data.get("address_2")
                        if address_2:
                            address2.delete(0, "end")
                            address2.insert(0, address_2 or "")
                        contact_no = data.get("contact_no")
                        if contact_no:
                            contact.delete(0, "end")
                            contact.insert(0, contact_no or "")
                        city_add = data.get("city")
                        if city_add:
                            city.delete(0, "end")
                            city.insert(0, city_add or "")
                        post_code = data.get("postcode")
                        if post_code:
                            postcode.delete(0, "end")
                            postcode.insert(0, post_code or "")
                        email_add = data.get("email")
                        if email_add:
                            email.delete(0, "end")
                            email.insert(0, email_add or "")

                        dbs = data.get("dbs_check")
                        if dbs:
                            dbsChecks.set(dbs or "N/A")

                        driving_licence = data.get("driver_license")
                        if driving_licence:
                            licence_no.delete(0, "end")
                            licence_no.insert(0, driving_licence or "")
                        driving_expire_date = data.get("expire_date")
                        if driving_expire_date:
                            expire_date.delete(0, "end")
                            expire_date.insert(0, driving_expire_date or "")
                        driver_dob = data.get("date_of_birth")
                        if driver_dob:
                            dob.delete(0, "end")
                            dob.insert(0, driver_dob or "")

                        name_of_bank = data.get("bank_name")
                        if name_of_bank:
                            bank_name.delete(0, "end")
                            bank_name.insert(0, name_of_bank or "")
                        name = data.get("name")
                        if name:
                            full_name.delete(0, "end")
                            full_name.insert(0, name or "")
                        acc_no = data.get("account_no")
                        if acc_no:
                            account_no.delete(0, "end")
                            account_no.insert(0, acc_no or "")
                        bank_sort_code = data.get("sort_code")
                        if bank_sort_code:
                            sort_code.delete(0, "end")
                            sort_code.insert(0, bank_sort_code or "")
                        ref = data.get("ref")
                        if ref:
                            reference.delete(0, "end")
                            reference.insert(0, ref or "")

                        level_of_education = data.get("education")
                        if level_of_education:
                            education_level.delete(0, "end")
                            education_level.insert(0, level_of_education or "")
                        name_of_uni = data.get("university")
                        if name_of_uni:
                            college.delete(0, "end")
                            college.insert(0, name_of_uni or "")
                        graduation = data.get("date_graduated")
                        if graduation:
                            graduation_date.delete(0, "end")
                            graduation_date.insert(0, graduation or "")

                        e_full_name_1 = data.get("e_full_name_1")
                        if e_full_name_1:
                            full_name1.delete(0, "end")
                            full_name1.insert(0, e_full_name_1 or "")
                        e_full_address_1 = data.get("e_full_address_1")
                        if e_full_address_1:
                            full_address1.delete(0, "end")
                            full_address1.insert(0, e_full_address_1 or "")
                        e_phone_1 = data.get("e_contact_1")
                        if e_phone_1:
                            phone1.delete(0, "end")
                            phone1.insert(0, e_phone_1 or "")
                        e_relation_1 = data.get("e_relation_1")
                        if e_relation_1:
                            relationship1.delete(0, "end")
                            relationship1.insert(0, e_relation_1 or "")
                        e_full_name_2 = data.get("e_full_name_2")
                        if e_full_name_2:
                            full_name2.delete(0, "end")
                            full_name2.insert(0, e_full_name_2 or "")
                        e_full_address_2 = data.get("e_full_address_2")
                        if e_full_address_2:
                            full_address2.delete(0, "end")
                            full_address2.insert(0, e_full_address_2 or "")
                        e_contact_2 = data.get("e_contact_2")
                        if e_contact_2:
                            phone2.delete(0, "end")
                            phone2.insert(0, e_contact_2 or "")
                        e_relation_2 = data.get("e_relation_2")
                        if e_relation_2:
                            relationship2.delete(0, "end")
                            relationship2.insert(0, e_relation_2 or "")

                        docs = data.get("documents", {})

                        stored_docs.clear()
                        stored_docs.update(docs)

                        for slot_key, var, entry in doc_rows:
                            document = stored_docs.get(slot_key)
                            if document:
                                var.set(document["document_type"])
                                entry.delete(0, "end")
                                entry.insert(0, "Document Available")

                        get_driver_status = data.get("status")
                        if get_driver_status:
                            driver_status.set(get_driver_status)
                        get_driver_score = data.get("score")
                        if get_driver_score:
                            if int(get_driver_score) <= 2:
                                driver_score_lbl.configure(text_color='red')
                            elif int(get_driver_score) <= 3:
                                driver_score_lbl.configure(text_color='#FF8C00')
                            else:
                                driver_score_lbl.configure(text_color='green')
                            driver_score.set(int(get_driver_score))

                        get_total_stops = data.get("total_stops")
                        if get_total_stops:
                            total_stop.delete(0, "end")
                            total_stop.insert(0, get_total_stops)

                        get_total_paid = data.get("total_paid")
                        if get_total_paid:
                            total_paid.delete(0, "end")
                            total_paid.insert(0, get_total_paid)

                        get_total_return = data.get("total_return")

                        if get_total_stops and get_total_return:
                            percent_calc = int(get_total_return) / int(get_total_stops) * 100

                            if percent_calc <= 2:
                                total_returns_lbl.configure(text_color='green')
                            elif percent_calc <= 10:
                                total_returns_lbl.configure(text_color='#FF8C00')
                            else:
                                total_returns_lbl.configure(text_color='red')
                            total_returns.set(int(get_total_return))

                        get_total_dispute = data.get("total_dispute")

                        if get_total_stops and get_total_dispute:
                            dispute_percent = int(get_total_dispute) / int(get_total_stops) * 100

                            if dispute_percent <= 1:
                                total_disputes_lbl.configure(text_color='green')
                            elif dispute_percent <= 3:
                                total_disputes_lbl.configure(text_color='#FF8C00')
                            else:
                                total_disputes_lbl.configure(text_color='red')
                            total_disputes.set(int(get_total_dispute))

                        update_button.configure(state='normal')

                    elif response.status_code == 500:
                        messagebox.showerror("Error", "Internal server error", icon="error")
                    elif response.status_code == 400:
                        messagebox.showerror("Error", "No data transmitted to the server", icon="error")
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Unable to process the info requested: {e}", icon="error")

            def download_documents(slot_key):
                ids = driver_id.get().strip()
                try:
                    num_id = int(ids)
                except ValueError as e:
                    messagebox.showerror("Error", f"Please enter driver ID number\n\n{e}")
                    return
                
                if slot_key not in stored_docs:
                    messagebox.showerror("Error", "No stored document available", icon="error")
                    return
                
                slot = slot_key.split("_")[1]

                try:
                    response = requests.post(
                        "https://courier-control.onrender.com/download_driver_document",
                        data={
                            "driver_id": num_id,
                            "slot": slot,
                        },
                        timeout=60,
                    )
                    response.raise_for_status()
                    save_path = filedialog.asksaveasfilename(
                        title="Save Document",
                        defaultextension=".bin",
                        initialfile=f"driver_{num_id}_document_{slot}.bin"
                    )

                    if not save_path:
                        return

                    with open(save_path, "wb") as file:
                        file.write(response.content)
                    
                    messagebox.showinfo("Success", "Document downloaded successfully", icon="info")
                except requests.exceptions.RequestException as e:
                    messagebox.showerror("Error", f"Unable to download document: {e}")
            
            def update_form_func():
                ids = driver_id.get().strip()
                first_name = fName.get().strip().title()
                if first_name == '':
                    messagebox_error('First Name')
                    fName.focus_set()
                    return
                last_name = lName.get().strip().title()
                if last_name == '':
                    messagebox_error('Last Name')
                    lName.focus_set()
                address_1 = address1.get().strip().title()
                address_2 = address2.get().strip().title()
                if not address_1 and not address_2:
                    messagebox_error('Address')
                    if not address_1:
                        address1.focus_set()
                    elif not address_2:
                        address2.focus_set()
                    return
                contact_no = contact.get().strip()
                if len(contact_no) > 11 or len(contact_no) < 11:
                    messagebox.showerror('Error', 'Please select valid contact number')
                    contact.focus_set()
                    return
                city_address = city.get().strip().title()
                if not city_address:
                    messagebox_error('City')
                    city.focus_set()
                    return
                postcode_address = postcode.get().strip().upper()
                if not postcode_address:
                    messagebox_error('Postcode')
                    postcode.focus_set()
                    return
                email_address = email.get().strip().lower()
                if not email_address:
                    messagebox_error('Email')
                    email.focus_set()
                    return
                dbs_check = dbsChecks.get()#default value as 'DBS Checks'
                if dbs_check == 'DBS Checks':
                    messagebox_error('Select DBS Check')
                    dbsChecks.focus_set()
                    return
                driving_licence = licence_no.get().strip().upper()
                if not driving_licence and len(driving_licence) != 11:
                    messagebox.showerror('Error', 'Please enter valid driving licence')
                    licence_no.focus_set()
                    return
                licence_expire_date = expire_date.get().strip()
                date_check = is_valid_date(licence_expire_date)
                if not licence_expire_date:
                    messagebox_error('Licence Expire Date')
                    expire_date.focus_set()
                    return
                if not date_check:
                    messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                    return
                date_of_birth = dob.get().strip()
                if not date_of_birth:
                    messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                    dob.focus_set()
                    return
                dob_check = is_valid_date(date_of_birth)
                if not dob_check:
                    messagebox.showerror('Error', 'Please enter date in correct format YYYY-MM-DD.')
                    return
                payment_type = payment.get()#default value as 'Payment Type'
                if payment_type == 'Payment Type':
                    messagebox_error('Payment type')
                    payment.focus_set()
                    return
                stop_price = stop_rate.get()#default value as 'Stop Rate Type' if stop rate is selected from payment_type
                standard_price = standard_rate.get().strip()#rate if standard is selected from stop_price
                variable_stop_from = variable_rate_from.get().strip()#stop number from if variable is selected from stop_price
                variable_price_from = variable_rate_price.get().strip()#price number from if variable is selected from stop_price
                variable_stop_to = after_variable.get().strip()#stop number to if variable is selected from stop_price
                variable_price_to = after_variable_price.get().strip()#price number to if variable is selected from stop_price
                day_price = other_rate.get().strip()#price number if Day Rate is selected from payment_type
                if payment_type == 'Stop Rate':
                    if stop_price == 'Stop Rate Type':
                        messagebox_error('Stop Rate')
                        stop_rate.focus_set()
                        return
                    elif stop_price == 'Standard':
                        if not standard_price:
                            messagebox_error('The standard price')
                            standard_rate.focus_set()
                            return
                    elif stop_price == 'Variable':
                        if not variable_stop_from or not variable_price_from or not variable_stop_to or not variable_price_to:
                            messagebox_error('Stop number and stop price')
                            if not variable_stop_from:
                                variable_rate_from.focus_set()
                                return
                            elif not variable_price_from:
                                variable_rate_price.focus_set()
                                return
                            elif not variable_stop_to:
                                after_variable.focus_set()
                                return
                            else:
                                after_variable_price.focus_set()
                                return
                            
                elif payment_type == 'Day Rate':
                    if not day_price:
                        messagebox_error('Day rate')
                        return
    
                bank = bank_name.get().strip().title()
                if not bank:
                    messagebox_error('Bank Name')
                    bank_name.focus_set()
                    return
                name = full_name.get().strip().title()
                if not name:
                    full_name.focus_set()
                    return
                account = account_no.get().strip()
                if not account:
                    account_no.focus_set()
                    return
                bank_sort_code = sort_code.get().strip()
                if not bank_sort_code:
                    sort_code.focus_set()
                    return
                ref = reference.get().strip()
                bonus = auto_bonus_var.get()#check box. below will appear if intvar is 1
                bonus_after_stop = after_stop_var.get()#check box. below will appear if intvar is 1
                stop_no = no_stop.get().strip()#valid if above is 1
                bonus_price = bonus_amount.get().strip()#valid if bonus checkbox is 1
                if bonus == 1:
                    if not bonus_price:
                        messagebox_error('Bonus price')
                        bonus_amount.focus_set()
                        return
                    if bonus_after_stop == 1:
                        if not stop_no:
                            messagebox_error('Bonus Stop')
                            no_stop.focus_set()
                            return
                completed_education = education_level.get().strip()
                university = college.get().strip()
                date_graduated = graduation_date.get().strip()
                full_name_1 = full_name1.get().strip().title()
                if not full_name_1:
                    messagebox_error('1st Emergency Contact Name')
                    full_name1.focus_set()
                    return
                full_address_1 = full_address1.get().strip().title()
                if not full_address_1:
                    messagebox_error('1st Emergency Contact Address')
                    full_address1.focus_set()
                    return
                contact_1 = phone1.get().strip()
                if not contact_1 or len(contact_1) != 11:
                    messagebox_error('1st Emergency Contact number')
                    phone1.focus_set()
                    return
                relation_1 = relationship1.get().strip().title()
                if not relation_1:
                    messagebox_error('1st Emergency Contact Relationship')
                    relationship1.focus_set()
                    return
                full_name_2 = full_name2.get().strip().title()
                full_address_2 = full_address2.get().strip().title()
                contact_2 = phone2.get().strip()
                relation_2 = relationship2.get().strip().title()
    
                tree_data = []
    
                for item_id in treeview3.get_children():
                    values = treeview3.item(item_id, 'values')
                    tree_data.append({
                        "deduction_type": values[0],
                        "amount": values[1]
                    })
                
                driver_status = driver_status_var.get()
    
                update_button.configure(state='disabled')
    
                data = {
                    "first_name": first_name,
                    "last_name": last_name,
                    "address_1": address_1,
                    "address_2": address_2,
                    "contact_no": contact_no,
                    "city_address": city_address,
                    "postcode_address": postcode_address,
                    "email_address": email_address,
                    "dbs_check": dbs_check,
                    "driving_licence": driving_licence,
                    "licence_expire_date": licence_expire_date,
                    "date_of_birth": date_of_birth,
                    "payment_type": payment_type,
                    "stop_price": stop_price,
                    "standard_price": standard_price,
                    "variable_stop_from": variable_stop_from,
                    "variable_price_from": variable_price_from,
                    "variable_stop_to": variable_stop_to,
                    "variable_price_to": variable_price_to,
                    "day_price": day_price,
                    "bank": bank,
                    "name": name,
                    "account": account,
                    "bank_sort_code": bank_sort_code,
                    "ref": ref,
                    "bonus": str(bonus),
                    "bonus_after_stop": str(bonus_after_stop),
                    "stop_no": stop_no,
                    "bonus_price": bonus_price,
                    "completed_education": completed_education,
                    "university": university,
                    "date_graduated": date_graduated,
                    "full_name_1": full_name_1,
                    "full_address_1": full_address_1,
                    "contact_1": contact_1,
                    "relation_1": relation_1,
                    "full_name_2": full_name_2,
                    "full_address_2": full_address_2,
                    "contact_2": contact_2,
                    "relation_2": relation_2,
                    "tree_data": json.dumps(tree_data),
                    "driver_id": ids,
                    "status": driver_status
                }
    
                data["doc_1_type"] = doc_1_var.get()
                data["doc_2_type"] = doc_2_var.get()
                data["doc_3_type"] = doc_3_var.get()
                data["doc_4_type"] = doc_4_var.get()
    
                with ExitStack() as stack:
                    files = []
    
                    for slot_key, file_path in selected_docs.items():
                        file = stack.enter_context(open(file_path, "rb"))
    
                        files.append((slot_key, (os.path.basename(file_path), file)))
    
                    response = requests.post(
                        "https://courier-control.onrender.com/update_driver",
                        data = data,
                        files = files,
                        timeout=60
                    )
    
                    response.raise_for_status()
    
                    response_data = response.json()
    
                    if response_data.get("status") == "success":
                        messagebox.showinfo("Success", response_data.get("message", "Driver information processed successfully"))
                        full_detail.destroy()
    
                    elif response_data.get("status") == "error":
                        messagebox.showerror("Error", response_data.get("message", "An error occurred while processing driver information. Please try again or contact app owner at j.mohamedjasim@outlook.com"))
                        update_button.configure(state='normal')
                        return
                    
            first_frame = ct.CTkFrame(full_detail)
            first_frame.pack(padx=10, pady=(10,5))

            driver_id = ct.CTkEntry(first_frame, width=60, placeholder_text="Search the driver by ID")
            driver_id.pack(side='left', padx=10, pady=10)
            driver_id.bind("<Return>", search_driver_details)

            update_button = ct.CTkButton(first_frame, text="Update Details", state='disabled', command=update_form_func)
            update_button.pack(side='right', padx=30, pady=10)

            stop_details = ct.CTkTabview(full_detail, width=850, height=850)
            stop_details.pack(expand=True, fill="both", padx=10, pady=10)

            stop_details.add("Wages")
            stop_details.add("Personal")
            stop_details.add("Driving License")
            stop_details.add("Bank Details")
            stop_details.add("Education")
            stop_details.add("Emergency")
            stop_details.add("Documents")
            stop_details.add("Status")

            stop_details.set("Wages")

            wages = stop_details.tab("Wages")
            personal = stop_details.tab("Personal")
            driving_license = stop_details.tab("Driving License")
            bank_details = stop_details.tab("Bank Details")
            education_tab = stop_details.tab("Education")
            emergency_tab = stop_details.tab("Emergency")
            documents_tab = stop_details.tab("Documents")
            status = stop_details.tab("Status")

            #Payment details:
            wages_scroll = ct.CTkScrollableFrame(wages, orientation="vertical")
            wages_scroll.pack(side='top', padx=5, pady=5, expand=True, fill='both')

            work_details = ct.CTkScrollableFrame(wages_scroll, label_text='Work Details')
            work_details.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            work_details._scrollbar.grid_remove()
    
            def payment_def(selected_value=None):#apply logic to get the payment details
                payment_type = selected_value if selected_value is not None else payment_var.get()
    
                if payment_type == 'Stop Rate':
                    stop_rate.grid()
                    other_rate.grid_remove()
                else:
                    stop_rate.grid_remove()
                    variable_rate_from.grid_remove()
                    variable_rate_price.grid_remove()
                    after_variable.grid_remove()
                    after_variable_price.grid_remove()
                    other_rate.grid()
            
            def payment_detail_def(selected_value=None):#apply logic to get the payment details
                stop_rate_type = selected_value if selected_value is not None else stop_rate_var.get()
    
                if stop_rate_type == 'Standard':
                    other_rate.grid_remove()
                    variable_rate_from.grid_remove()
                    variable_rate_price.grid_remove()
                    after_variable.grid_remove()
                    after_variable_price.grid_remove()
                    standard_rate.grid()
                else:
                    standard_rate.grid_remove()
                    variable_rate_from.grid()
                    variable_rate_price.grid()
                    after_variable.grid()
                    after_variable_price.grid()
    
            payment_var = ct.StringVar(value='Payment Type')
            payment = ct.CTkComboBox(work_details, width=150, variable=payment_var, values=['Stop Rate', 'Day Rate'], state='readonly', command=payment_def)
            payment.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            stop_rate_var = ct.StringVar(value='Stop Rate Type')
            stop_rate = ct.CTkComboBox(work_details, width=150, variable=stop_rate_var, values=['Standard', 'Variable'], state='readonly', command=payment_detail_def)
            stop_rate.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
            stop_rate.grid_remove()
    
            other_rate = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
            other_rate.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
            other_rate.grid_remove()
            other_rate.configure(validate="key", validatecommand=(other_rate.register(allow_decimal), "%P"))
    
            standard_rate = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
            standard_rate.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
            standard_rate.grid_remove()
            standard_rate.configure(validate="key", validatecommand=(standard_rate.register(allow_decimal), "%P"))
    
            variable_rate_from = ct.CTkEntry(work_details, placeholder_text='From Stop', width=100)
            variable_rate_from.grid(row=2, column=1, padx=(10,0), pady=(10,0), sticky='w')
            variable_rate_from.grid_remove()
            variable_rate_from.configure(validate="key", validatecommand=(variable_rate_from.register(allow_numbers_only), "%P"))
    
            variable_rate_price = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
            variable_rate_price.grid(row=2, column=2, padx=(10,0), pady=(10,0), sticky='w')
            variable_rate_price.grid_remove()
            variable_rate_price.configure(validate="key", validatecommand=(variable_rate_price.register(allow_decimal), "%P"))
    
            after_variable = ct.CTkEntry(work_details, placeholder_text='After Stop', width=100)
            after_variable.grid(row=2, column=3, padx=(10,0), pady=(10,0), sticky='w')
            after_variable.grid_remove()
            after_variable.configure(validate="key", validatecommand=(after_variable.register(allow_numbers_only), "%P"))
    
            after_variable_price = ct.CTkEntry(work_details, placeholder_text='In Pounds', width=100)
            after_variable_price.grid(row=2, column=4, padx=(10,0), pady=(10,0), sticky='w')
            after_variable_price.grid_remove()
            after_variable_price.configure(validate="key", validatecommand=(after_variable_price.register(allow_decimal), "%P"))
    
            bonus = ct.CTkScrollableFrame(wages_scroll, label_text='Bonus Details')
            bonus.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            bonus._scrollbar.grid_remove()
    
            def auto_bonus_toggle():
                if auto_bonus_var.get() == 1:
                    after_stop.grid()
                    bonus_amount.grid()
                else:
                    after_stop.grid_remove()
                    no_stop.grid_remove()
                    bonus_amount.grid_remove()
    
            def after_stop_toggle():
                if after_stop_var.get() == 1:
                    no_stop.grid()
                    bonus_amount.grid()
                else:
                    no_stop.grid_remove()
    
            auto_bonus_var = ct.IntVar(value=0)
            auto_bonus = ct.CTkCheckBox(bonus, text='Auto Bonus', variable=auto_bonus_var, command=auto_bonus_toggle)
            auto_bonus.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            after_stop_var = ct.IntVar(value=0)
            after_stop = ct.CTkCheckBox(bonus, text='Add Bonus After Certain Stop', variable=after_stop_var, command=after_stop_toggle)
            after_stop.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
            after_stop.grid_remove()
    
            no_stop = ct.CTkEntry(bonus, placeholder_text='No Of Stop', width=100)
            no_stop.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
            no_stop.grid_remove()
            no_stop.configure(validate="key", validatecommand=(no_stop.register(allow_numbers_only), "%P"))
    
            bonus_amount = ct.CTkEntry(bonus, placeholder_text='Bonus Amount', width=100)
            bonus_amount.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='e')
            bonus_amount.grid_remove()
            bonus_amount.configure(validate="key", validatecommand=(bonus_amount.register(allow_decimal), "%P"))

            deduction = ct.CTkScrollableFrame(wages_scroll, label_text='Deductions Reoccurance', height=500)
            deduction.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            deduction._scrollbar.grid_remove()
    
            treeview_frame = ct.CTkFrame(deduction)
            treeview_frame.pack(side='top', pady=(10,0), expand=True, fill='y')
    
            style = ttk.Style()
            style.theme_use("default")
            style.configure(
                "Treeview",
                background="#2b2b2b",
                foreground="white",
                fieldbackground="#2b2b2b",
                borderwidth=0,
                rowheight=28,
            )
            style.configure(
                "Treeview.Heading",
                background="#1f1f1f",
                foreground="white",
                relief="flat",
            )
            style.map("Treeview.Heading", background=[("active", "#060606")])
    
            columns= ('deduction', 'cost')
    
            treeview3 = ttk.Treeview(treeview_frame, columns=columns, show='headings')
            treeview3.pack(fill='both', expand=True)
    
            treeview3.heading("deduction", text="Deduction")
            treeview3.heading("cost", text="Cost")
    
            frame_action = ct.CTkFrame(deduction)
            frame_action.pack(side='top', expand=True, fill='y')
    
            def delete_row():
                selection_item = treeview3.selection()
    
                if not selection_item:
                    messagebox.showerror('Error', 'No item is selected.', icon='error')
                    return
    
                treeview3.delete(selection_item)
    
            def add_row():
                deductionList = deduction_list.get()
                price = deduction_price.get()
    
                if deductionList == 'Select Reoccurance Value' or not price:
                    messagebox.showerror('Error', 'Please select reoccurance value or price')
                
                treeview3.insert("", "end", values=(deductionList, price))
    
            delete = ct.CTkButton(frame_action, text='Delete', command=delete_row)
            delete.pack(side='left', padx=(10,0), pady=(10,0))
    
            frame_values = ct.CTkFrame(deduction)
            frame_values.pack(side='top', expand=True, fill='y')
    
            deduction_values = ['Van', 'PCN', 'Fuel', 'Insurance', 'Damage', 'Repair', 'Late Return', 'Tolls', 'Damaged Parcel Claims', 'Device Lost / Damaged Uniform', 'Admin / Accounting / Platform', 'Cash Advance / Loans']
    
            deduction_var = ct.StringVar(value='Select Reoccurance Value')
            deduction_list = ct.CTkComboBox(frame_values, values=deduction_values, variable=deduction_var, width=300, state='readonly')
            deduction_list.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            deduction_price = ct.CTkEntry(frame_values, placeholder_text='Enter Amount')
            deduction_price.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')
            deduction_price.configure(validate="key", validatecommand=(deduction_price.register(allow_decimal), "%P"))
    
            add_button = ct.CTkButton(frame_values, text='Add', command=add_row)
            add_button.grid(row=0, column=2, padx=(10,0), pady=(10,0), sticky='w')

            frame_for_personal = ct.CTkScrollableFrame(personal, label_text='Personal Details')
            frame_for_personal.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            frame_for_personal._scrollbar.grid_forget()
    
            fName = ct.CTkEntry(frame_for_personal, placeholder_text='First Name', width=250)
            fName.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            lName = ct.CTkEntry(frame_for_personal, placeholder_text='Last Name', width=250)
            lName.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')
    
            address1 = ct.CTkEntry(frame_for_personal, placeholder_text='Address 1', width=300)
            address1.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            address2 = ct.CTkEntry(frame_for_personal, placeholder_text='Address 2', width=300)
            address2.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            contact = ct.CTkEntry(frame_for_personal, placeholder_text='Contact Number', width=250)
            contact.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')
            contact.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))
    
            city = ct.CTkEntry(frame_for_personal, placeholder_text='City', width=250)
            city.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')
    
            postcode = ct.CTkEntry(frame_for_personal, placeholder_text='Postcode', width=250)
            postcode.grid(row=2, column=1, padx=(10,0), pady=(10,0), sticky='w')
    
            email = ct.CTkEntry(frame_for_personal, placeholder_text='Email', width=250)
            email.grid(row=3, column=1, padx=(10,0), pady=(10,0), sticky='w')
    
            licence_check = ct.CTkScrollableFrame(driving_license, label_text='Licence Details')
            licence_check.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            licence_check._scrollbar.grid_remove()
    
            dbsChecks_var = ct.StringVar(value='DBS Checks')
            dbsChecks = ct.CTkComboBox(licence_check, width=150, variable=dbsChecks_var, values=['Yes', 'No', 'N/A'], state='readonly')
            dbsChecks.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            licence_no = ct.CTkEntry(licence_check, placeholder_text='Driving Licence', width=300)
            licence_no.grid(row=0, column=1, columnspan=2, pady=(10,0), padx=(10,0), sticky='w')
    
            expire_date = ct.CTkEntry(licence_check, placeholder_text='Expiry Date YYYY-MM-DD', width=200)
            expire_date.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w', columnspan=2)
            expire_date.configure(validate="key", validatecommand=(expire_date.register(allow_date_chars), "%P"))
            expire_date.bind("<KeyRelease>", lambda event, entry=expire_date: format_date(event, entry))
    
            dob = ct.CTkEntry(licence_check, placeholder_text='Date of Birth YYYY-MM-DD', width=200)
            dob.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='e', columnspan=2)
            dob.configure(validate="key", validatecommand=(dob.register(allow_date_chars), "%P"))
            dob.bind("<KeyRelease>", lambda event, entry=dob: format_date(event, entry))

            #Bank Details tab:
            payment_card = ct.CTkScrollableFrame(bank_details, label_text='Payment Card Details')
            payment_card.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            payment_card._scrollbar.grid_remove()
    
            bank_name = ct.CTkEntry(payment_card, placeholder_text='Bank Name', width=300)
            bank_name.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            full_name = ct.CTkEntry(payment_card, placeholder_text='Full Name', width=300)
            full_name.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            account_no = ct.CTkEntry(payment_card, placeholder_text='Account Number', width=300)
            account_no.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')
            account_no.configure(validate="key", validatecommand=(account_no.register(allow_numbers_only), "%P"))
    
            def allow_sort_code_chars(P):
                if len(P) > 8:
                    return False
                return all(ch.isdigit() or ch == "-" for ch in P)
    
    
            def format_sort_code(event=None):
                # Skip auto-dashing when pressing Backspace or Delete so erasing works naturally
                if event and event.keysym in ("BackSpace", "Delete"):
                    return
    
                raw = sort_code.get().replace("-", "")[:6]
                digits_only = "".join(ch for ch in raw if ch.isdigit())
    
                parts = [digits_only[i : i + 2] for i in range(0, len(digits_only), 2)]
                formatted = "-".join(parts)
    
                if sort_code.get() != formatted:
                    sort_code.delete(0, "end")
                    sort_code.insert(0, formatted)
                    sort_code.icursor("end")
    
            sort_code = ct.CTkEntry(payment_card, placeholder_text='Sort Code', width=100)
            sort_code.grid(row=1, column=2, padx=(10,0), pady=(10,0), sticky='w')
            sort_code.configure(
                validate="key",
                validatecommand=(sort_code.register(allow_sort_code_chars), "%P"),
            )
            sort_code.bind("<KeyRelease>", format_sort_code)
    
            reference = ct.CTkEntry(payment_card, placeholder_text='Reference', width=300)
            reference.grid(row=4, column=0, padx=(10,0), pady=(10,0), sticky='w')

            #education tab
            education = ct.CTkScrollableFrame(education_tab, label_text='Education')
            education.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            education._scrollbar.grid_remove()

            education_level = ct.CTkEntry(education, placeholder_text='Level of Education Completed', width=300)
            education_level.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

            college = ct.CTkEntry(education, placeholder_text='College/University Attended', width=300)
            college.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

            graduation_date = ct.CTkEntry(education, placeholder_text='Graduation Date YYYY-MM-DD', width=210)
            graduation_date.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
            graduation_date.configure(validate="key", validatecommand=(graduation_date.register(allow_date_chars), "%P"))
            graduation_date.bind("<KeyRelease>", lambda event, entry=graduation_date: format_date(event, entry))

            #emergency tab
            emergency = ct.CTkScrollableFrame(emergency_tab, label_text='Emergency Contact')
            emergency.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            emergency._scrollbar.grid_remove()
    
            contact_1 = ct.CTkFrame(emergency)
            contact_1.pack(side='left', padx=5, pady=5)
    
            full_name1 = ct.CTkEntry(contact_1, placeholder_text='Full Name', width=300)
            full_name1.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            full_address1 = ct.CTkEntry(contact_1, placeholder_text='Full Address', width=300)
            full_address1.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            phone1 = ct.CTkEntry(contact_1, placeholder_text='Phone number', width=300)
            phone1.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
            phone1.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))
    
            relationship1 = ct.CTkEntry(contact_1, placeholder_text='Relation to Employee', width=300)
            relationship1.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            contact_2 = ct.CTkFrame(emergency)
            contact_2.pack(side='left', padx=5, pady=5)
    
            full_name2 = ct.CTkEntry(contact_2, placeholder_text='Full Name', width=300)
            full_name2.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            full_address2 = ct.CTkEntry(contact_2, placeholder_text='Full Address', width=300)
            full_address2.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')
    
            phone2 = ct.CTkEntry(contact_2, placeholder_text='Phone number', width=300)
            phone2.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')
            phone2.configure(validate="key", validatecommand=(contact.register(allow_numbers_only), "%P"))
    
            relationship2 = ct.CTkEntry(contact_2, placeholder_text='Relation to Employee', width=300)
            relationship2.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')

            #Documents tab
            selected_docs = {}
            stored_docs = {}
            PLACEHOLDER = "Select a Document"
    
            def get_docs(slot_key: str, doc_type: str, entry, event=None):
                if not doc_type or doc_type == PLACEHOLDER:
                    return
                
                file_path = filedialog.askopenfilename(
                    title=f"Select {doc_type}",
                    filetypes=[
                        ("Documents & Images", "*.pdf *.png *.jpg *.jpeg"),
                        ("PDF files", "*.pdf"),
                        ("Images", "*.png *.jpg *.jpeg"),
                        ("All files", "*.*"),
                    ],
                )
    
                if not file_path:
                    return
    
                selected_docs[slot_key] = file_path
    
                entry.delete(0,'end')
                entry.insert(0, os.path.basename(file_path))

            docs_to_upload = ct.CTkScrollableFrame(documents_tab, label_text='Upload Documents')
            docs_to_upload.pack(side='top', padx=5, pady=5, expand=True, fill='both')
            docs_to_upload._scrollbar.grid_remove()

            doc_1_var = ct.StringVar(value='Select a Document')
            doc_1 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_1_var, state='readonly')
            doc_1.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

            docs_1 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
            docs_1.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

            doc_1_download = ct.CTkLabel(docs_to_upload, text="Download", font=("Helvatica", 14, "bold"), text_color='green', cursor='hand2')
            doc_1_download.grid(row=0, column=2, padx=(10,0), pady=(10,0), sticky='w')
            doc_1_download.bind("<Button-1>", lambda e: download_documents("doc_1"))

            doc_2_var = ct.StringVar(value='Select a Document')
            doc_2 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_2_var, state='readonly')
            doc_2.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='w')

            docs_2 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
            docs_2.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')

            doc_2_download = ct.CTkLabel(docs_to_upload, text="Download", font=("Helvatica", 14, "bold"), text_color='green', cursor='hand2')
            doc_2_download.grid(row=1, column=2, padx=(10,0), pady=(10,0), sticky='w')
            doc_2_download.bind("<Button-1>", lambda e: download_documents("doc_2"))

            doc_3_var = ct.StringVar(value='Select a Document')
            doc_3 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_3_var, state='readonly')
            doc_3.grid(row=2, column=0, padx=(10,0), pady=(10,0), sticky='w')

            docs_3 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
            docs_3.grid(row=2, column=1, padx=(10,0), pady=(10,0), sticky='w')

            doc_3_download = ct.CTkLabel(docs_to_upload, text="Download", font=("Helvatica", 14, "bold"), text_color='green', cursor='hand2')
            doc_3_download.grid(row=2, column=2, padx=(10,0), pady=(10,0), sticky='w')
            doc_3_download.bind("<Button-1>", lambda e: download_documents("doc_3"))

            doc_4_var = ct.StringVar(value='Select a Document')
            doc_4 = ct.CTkComboBox(docs_to_upload, values=documents, width=300, variable=doc_4_var, state='readonly')
            doc_4.grid(row=3, column=0, padx=(10,0), pady=(10,0), sticky='w')

            docs_4 = ct.CTkEntry(docs_to_upload, placeholder_text='Select Doc From Folder', width=300)
            docs_4.grid(row=3, column=1, padx=(10,0), pady=(10,0), sticky='w')

            doc_4_download = ct.CTkLabel(docs_to_upload, text="Download", font=("Helvatica", 14, "bold"), text_color='green', cursor='hand2')
            doc_4_download.grid(row=3, column=2, padx=(10,0), pady=(10,0), sticky='w')
            doc_4_download.bind("<Button-1>", lambda e: download_documents("doc_4"))

            doc_rows = [
                ("doc_1", doc_1_var, docs_1),
                ("doc_2", doc_2_var, docs_2),
                ("doc_3", doc_3_var, docs_3),
                ("doc_4", doc_4_var, docs_4),
            ]

            for slot_key, var, entry in doc_rows:
                entry.bind("<Button-1>", lambda e, k=slot_key, v=var, ent=entry: get_docs(k, v.get(), ent, e))

            #status tab
            driver_status_var = ct.StringVar(value="Select Driver Status")
            driver_status = ct.CTkComboBox(status, values=driver_status_list, width=300, variable=driver_status_var, state='readonly')
            driver_status.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

            driver_score_lbl = ct.CTkLabel(status, text="Driver Score", font=("Helvatica", 14, 'bold'), text_color='green')
            driver_score_lbl.grid(row=1, column=0, padx=(10,0), pady=(10,0), sticky='e')

            driver_score = ct.CTkSlider(status, from_=0, to=5, width=300, state='disabled')
            driver_score.grid(row=1, column=1, padx=(10,0), pady=(10,0), sticky='w')
            driver_score.set(0)

            total_stop = ct.CTkEntry(status, placeholder_text="Total Stops", width=300)
            total_stop.grid(row=3, column=0, padx=(10,0), pady=(10,0))

            total_paid = ct.CTkEntry(status, placeholder_text="Total Payment", width=300)
            total_paid.grid(row=3, column=1, padx=(10,0), pady=(10,0), sticky='w')

            total_returns_lbl = ct.CTkLabel(status, text="Total Returns", font=("Helvatica", 14, 'bold'), text_color='red')
            total_returns_lbl.grid(row=4, column=0, padx=(10,0), pady=(10,0), sticky='e')

            total_returns = ct.CTkSlider(status, from_=0, to=int(total_stop.get() or 1), width=300, state='disabled')
            total_returns.grid(row=4, column=1, padx=(10,0), pady=(10,0), sticky='w')
            total_returns.set(0)

            total_disputes_lbl = ct.CTkLabel(status, text="Total Delivery Disputes", font=("Helvatica", 14, 'bold'), text_color='red')
            total_disputes_lbl.grid(row=5, padx=(10,0), pady=(10,0), sticky='e')

            total_disputes = ct.CTkSlider(status, from_=0, to=int(total_stop.get() or 1), width=300)
            total_disputes.grid(row=5, column=1, padx=(10,0), pady=(10,0), sticky='w')
            total_disputes.set(0)

            driver_id.delete(0, "end")
            driver_id.insert(0, caseID)
            search_driver_details()

        search_frame = ct.CTkScrollableFrame(frame2, label_text='Search', height=70)
        search_frame.pack(side='top', padx=5, pady=5, expand=True, fill='both')
        search_frame._scrollbar.grid_remove()

        company_select_var = ct.StringVar(value='Select Company')
        company_select = ct.CTkComboBox(search_frame, values=[], variable=company_select_var, state='readonly')
        company_select.grid(row=0, column=0, padx=(10,0), pady=(10,0), sticky='w')

        search_button = ct.CTkButton(search_frame, text="Search", cursor='hand2', command=search_drivers_in_thread)
        search_button.grid(row=0, column=1, padx=(10,0), pady=(10,0), sticky='w')

        plan_button = ct.CTkButton(search_frame, text='Plan', command=plan_toplevel)
        plan_button.grid(row=0, column=2, padx=(10,0), pady=(10,0), sticky='w')

        delete_driver = ct.CTkButton(search_frame, text='Remove Driver', command=remove_drivers)
        delete_driver.grid(row=0, column=3, padx=(10,0), pady=(10,0), sticky='w')

        detail_treeview = ct.CTkFrame(frame2)
        detail_treeview.pack(side='top', padx=5, pady=5, expand=True, fill='both')

        columns = ('first_name', 'last_name', 'work_address', 'stop', 'wages', 'bonus', 'deduction', 'status')
        treeview2 = ttk.Treeview(detail_treeview, columns=columns, show='headings', height=28)
        treeview2.pack(fill='both', expand=True)

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            borderwidth=0,
            rowheight=28,
        )
        style.configure(
            "Treeview.Heading",
            background="#1f1f1f",
            foreground="white",
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", "#060606")])

        treeview2.heading('first_name', text='First Name')
        treeview2.heading('last_name', text='Last Name')
        treeview2.heading('work_address', text='Work Address')
        treeview2.heading('stop', text='Stop')
        treeview2.heading('wages', text='Wages')
        treeview2.heading('bonus', text='Bonus')
        treeview2.heading('deduction', text='Deduction')
        treeview2.heading('status', text='Status')

        treeview2.column('first_name', width=130)
        treeview2.column('last_name', width=130)
        treeview2.column('work_address', width=250)
        treeview2.column('stop', width=40)
        treeview2.column('wages', width=40)
        treeview2.column('bonus', width=50)
        treeview2.column('deduction', width=90)
        treeview2.column('status', width=60)

        treeview2.bind("<Double-1>", driver_full_detail)

        get_csp()


    img_path = resource_path('pics/dashboard.PNG')
    pil_img = Image.open(img_path)
    dash_img = ct.CTkImage(light_image=pil_img, dark_image=pil_img, size=(40, 35))

    dash_label = ct.CTkLabel(frame, image = dash_img, cursor='hand2', text="")
    dash_label.pack(side='top', pady=10)
    #dash_label.bind("<Button-1>", lambda e:pre_brief())

    img_path1 = resource_path('pics/addDriver.PNG')
    pil_img1 = Image.open(img_path1)
    driver_img = ct.CTkImage(light_image=pil_img1, dark_image=pil_img1, size=(40, 30))

    driver_label = ct.CTkLabel(frame, image=driver_img, cursor='hand2', text='')
    driver_label.pack(side='top', pady=5)
    driver_label.bind("<Button-1>", add_driver)

    img_path2 = resource_path('pics/addData.PNG')
    pil_img2 = Image.open(img_path2)
    add_data = ct.CTkImage(light_image=pil_img2, dark_image=pil_img2, size=(40, 35))

    data_label = ct.CTkLabel(frame, image=add_data, cursor='hand2', text='')
    data_label.pack(side='top', pady=5)
    data_label.bind("<Button-1>", add_datas)

    img_path3 = resource_path('pics/vehicle.PNG')
    pil_img3 = Image.open(img_path3)
    add_vehicle = ct.CTkImage(light_image=pil_img3, dark_image=pil_img3, size=(40, 35))

    vehicle_label = ct.CTkLabel(frame, image=add_vehicle, cursor='hand2', text='')
    vehicle_label.pack(side='top', pady=5)
    #vehicle_label.bind("<Button-1>", )