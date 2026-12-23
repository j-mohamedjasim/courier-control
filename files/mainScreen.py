import customtkinter as ct
from tkinter import messagebox, filedialog
from tkinter import ttk
import requests
import threading
from PIL import Image, ImageTk
import os
import sys
import re
from datetime import datetime
from contextlib import ExitStack
import json

documents = ['Payslip', 'Driving License', 'Birth Certificate', 'Proof Of Address']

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
        for widget in frame2.winfo_children():
            widget.destroy()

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
            company = companyList.get()#default value as 'Select Company'
            if company == 'Select Company':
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
                "bonus_after_stop": bonus_after_stop,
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
                "tree_data": json.dumps(tree_data)
            }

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
        payment = ct.CTkComboBox(work_details, width=150, variable=payment_var, values=['Stop Rate', 'Day Rate', 'Weekly', 'Monthly'], state='readonly', command=payment_def)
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
        style.map("Treeview.Heading", background=[("active", "#333333")])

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

        information = ct.CTkLabel(frame_values, text="Only use this option if the payment needs to be reoccured everytime when you pay the wages.", text_color='green', font=("Helvatica", 16, "italic"))
        information.grid(row=1, column=0, columnspan=3, padx=(10,0), pady=(10,0))

        submit_form = ct.CTkButton(deduction, text='Submit Form', command=submit_form_func)
        submit_form.pack(side='right', padx=130, pady=50)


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
    #data_label.bind("<Button-1>", )