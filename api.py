import os
import stripe
from flask import Flask, request, jsonify
import psycopg2
from datetime import datetime, timedelta, timezone
from psycopg2.extras import Json
from werkzeug.utils import secure_filename
import json
from decimal import Decimal
from flask import send_file
from io import BytesIO

def todayDate():
    today = datetime.today()
    tdate = today.strftime('%Y-%m-%d')
    return tdate

app = Flask(__name__)
stripe.api_key = os.environ["STRIPE_SECRET_KEY"]

PLANS = {
    "Monthly": {"price_id": "price_1UdWAh0mMuJIAd5uRNZYabo9", "mode": "subscription"},
    "One Time": {"price_id": "price_1UdWAh0mMuJIAd5uVXTumuD7", "mode": "payment"},
    "Yearly": {"price_id": "price_1UdWAh0mMuJIAd5u22zNY1oM", "mode": "subscription"},
}

def get_db():
    return psycopg2.connect(os.getenv("CC_CONNECTION"))

def get_gmail():
    return os.getenv("GMAIL")

@app.route("/price-plan", methods=["POST"])
def price_plan():
    return jsonify({"One time": 20.00, "Monthly": 10.00, "Annually": 120.00})

@app.route("/create-checkout", methods=["POST"])
def create_checkout():
    data = request.get_json()
    if not data or data.get("selected_plan") not in PLANS:
        return jsonify({"error": "Invalid plan selected"}), 400

    plan = PLANS[data["selected_plan"]]

    try:
        customer = stripe.Customer.create(
            name=data["name"],
            email=data["email"],
            address={"postal_code": data["postcode"], "country": "GB"},
        )

        session = stripe.checkout.Session.create(
            mode=plan["mode"],
            customer=customer.id,
            line_items=[{"price": plan["price_id"], "quantity": 1}],
            success_url="https://courier-control.onrender.com/success?session_id={CHECKOUT_SESSION_ID}&email={email}&name={name}&plan={plan}",
            cancel_url="https://courier-control.onrender.com/cancel",
        )

        return jsonify({"checkout_url": session.url, "session_id": session.id})

    except Exception as e:
        print("STRIPE ERROR:", str(e))
        return jsonify({"error": str(e)}), 500

@app.route("/success")
def payment_success():
    session_id = request.args.get("session_id")
    email = request.args.get("email")
    name = request.args.get("name")
    plan = request.args.get("plan")
    tdate = todayDate()
    if session_id:
        session = stripe.checkout.Session.retrieve(session_id)
        conn = get_db()
        cur = conn.cursor()

        cur.execute("""INSERT INTO customer_plan (company, name, address1, address2, city, postcode, job_title, email, username, password, NOW(), date, session, subscription_type) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",("", name, "", "", "", "", "", email, "", "", tdate, session_id, plan))

        conn.commit()
        cur.close()
        conn.close()
        if session.payment_status == "paid":
            return "Payment successful! You can close this browser tab and return to Courier Control."
    return "Payment pending or invalid.", 400

@app.route("/check-paid", methods=["POST"])
def checkIfPaid():

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No Data Received From User"}), 400

    username = data["username"]
    email = data["email"]
    session = data["session_id"]
    con = get_db()
    cur = con.cursor()

    cur.execute("""SELECT subscription_type, date, session FROM customer_plan WHERE email = %s OR username = %s OR session = %s ORDER BY id DESC LIMIT 1""",(email, username, session))

    row = cur.fetchone()

    con.commit()
    con.close()
    cur.close()

    if row:
        subscription = row[0]
        paid_date = row[1]
        session = row[2]

        if subscription == 'One Time':
            if isinstance(paid_date, datetime):
                paid_date = paid_date.date()
            elif isinstance(paid_date, str):
                paid_date = datetime.strptime(paid_date.strip(), "%Y-%m-%d").date()

            today_utc = datetime.now(timezone.utc).date()
            date_elapsed = (today_utc - paid_date).days

            if date_elapsed <= 31:
                return jsonify({"success": True})
            else:
                return jsonify({"error": False})
        else:
            try:
                active = is_subscription_active(session_id = session)
                if active:
                    return jsonify({"success": True, "active": True})
                return jsonify({"success": False, "active": False})
            except Exception as e:
                print("STRIPE CHECK ERROR", str(e))
                return jsonify({"error": str(e)}), 500

@app.route("/check-unique", methods=["POST"])
def check_unique():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No Data Received From User"}), 400

    email = (data.get("email") or "").strip()
    username = (data.get("username") or "").strip()
    company = (data.get("company") or "").strip()

    con = get_db()
    c=con.cursor()
    c.execute("SELECT * FROM customer_plan WHERE (email = %s OR username = %s) AND company = %s LIMIT 1",(email or None, username or None, company),)
    row = c.fetchone()

    c.close()
    con.close()

    if row:
        return jsonify({"unique": False, "error": "Email or username already exists"}), 200
    return jsonify({"unique": True, "success": True}), 200

@app.route("/create-account", methods=["POST"])
def create_account():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No Data Received From User"}), 400

    company = (data.get("company") or "").strip()
    name = (data.get("name") or "").strip()
    address1 = (data.get("address1") or "").strip()
    address2 = (data.get("address2") or "").strip()
    city = (data.get("city") or "").strip()
    postcode = (data.get("postcode") or "").strip()
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    userJob = (data.get("userJob") or "").strip()
    email = (data.get("email") or "").strip()
    accType = (data.get("account") or "").strip()

    if not username and not email:
        return jsonify({"error": "Username or email is required"}), 400

    con = None
    c = None
    updated_rows = 0

    try:
        con = get_db()
        c = con.cursor()
        if accType == "Paid":
            c.execute("UPDATE customer_plan SET company = %s, name = %s, address1 = %s, address2 = %s, city = %s, postcode = %s, username = %s, password = %s, job_title = %s WHERE username = %s OR email = %s",(company, name, address1, address2, city, postcode, username, password, userJob, username or None, email or None,),)

            updated_rows = c.rowcount
        else:
            c.execute("""INSERT INTO customer_plan (company, name, address1, address2, city, postcode, job_title, email, username, password, datetime, date, subscription_type, account_status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW(), 'Basic', 'Active')""",(company, name, address1, address2, city, postcode, userJob, email, username, password),)

            updated_rows = c.rowcount

        con.commit()
    except Exception as e:
        if con:
            con.rollback()
        print("CREATE ACCOUNT ERROR:", str(e))
        return jsonify({"error": str(e)}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

    if updated_rows == 0:
        return jsonify({"success": False, "error": "No matching payment record found with provided credentials."}), 404

    return jsonify({"success": True})

@app.route("/cancel")
def payment_cancel():
    return "Payment cancelled. You can close this browser tab and return to Courier Control."

#forget password
@app.route("/check-email", methods=["POST"])
def checkIfEmailExist():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Username or email is required"}), 400

    email = (data.get("email") or "").strip()

    if not email:
        return jsonify({"error": "Email is required"}), 400

    con = None
    c = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT email FROM customer_plan WHERE LOWER(email) = %s LIMIT 1",(email,),)
        row = c.fetchone()

        if row:
            return jsonify({"success": True}), 200
        else:
            return jsonify({"error":"Email does not match."}), 200
        
    except Exception as e:
        if con:
            con.rollback()
        print(str(e))
        return jsonify({"error": str(e)}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

@app.route("/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No data sent to server."}), 400

    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"error": "Email or Password is empty."}), 400

    con = None
    c = None

    count = 0

    try:
        con = get_db()
        c = con.cursor()
        c.execute("UPDATE customer_plan SET password = %s AND account_status = %s WHERE email = %s",(password, "Active", email),)
        count += c.rowcount
        
        con.commit()

    except Exception as e:
        if con:
            con.rollback()
        print("RESET PASSWORD ERROR", str(e))
        return jsonify({"error", str(e)}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

    if count == 0:
        return jsonify({"success": False, "error": "No matching payment record found with provided credentials."}), 404
    return jsonify({"success": True}), 200

#account-info:

@app.route("/lock-account", methods=["POST"])
def account_lock():
    data = request.get_json()
    if not data:
        return jsonify({"error", "No data received from user"}), 400

    email = (data.get("email") or "").lower().strip()

    if not email:
        print("NO EMAIL RECEIVED FROM USER")
        return jsonify({"error", "Email not received from user"}), 400

    con = None
    c = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("UPDATE customer_plan SET account_status = %s WHERE email = %s",("Locked", email),)

        con.commit()
        return jsonify({"success": True}), 200
    except Exception as e:
        if con:
            con.rollback()
        print("ACCOUNT DID NOT LOCK")
        return jsonify({"error", str(e)}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data:
        return jsonify({"error", "No Data From User"}), 400
    email = (data.get("email") or "").lower().strip()
    password = (data.get("password") or "").strip()

    con = None
    c = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT email, username, password, account_status, company, name, job_title, subscription_type FROM customer_plan WHERE (LOWER(email) = %s OR LOWER(username) = %s) AND password = %s",(email, email, password),)

        row = c.fetchone()

        emails = row[1]
        username = row[2]
        company = row[3]
        name = row[4]
        job_title = row[5]
        subscription = row[6]

        if row[3] == "Active":
            return jsonify({"success": True, "email": emails, "username": username, "company": company, "name": name, "job_title": job_title, "subscription": subscription}), 200
        elif row[3] == "Locked":
            return jsonify({"success": False}), 200
        else:
            return jsonify({"success": False}), 404
    except Exception as e:
        if con:
            con.rollback()
        print("LOGIN NOT SUCCESSFULL")
        return jsonify({"error", str(e)}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#to add new driver to the database
@app.route("/add_driver", methods=["POST"])
def add_driver():
    try:
        #driver personal information
        company = request.form.get("company")
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        work_address = request.form.get("work_address")
        address_1 = request.form.get("address_1")
        address_2 = request.form.get("address_2")
        contact_no = request.form.get("contact_no")
        city_address = request.form.get("city_address")
        postcode_address = request.form.get("postcode_address")
        email_address = request.form.get("email_address")

        #driver documnent information
        dbs_check = request.form.get("dbs_check")
        driving_license = request.form.get("driving_licence")
        license_expire_date = request.form.get("licence_expire_date")
        date_of_birth = request.form.get("date_of_birth")

        #payment information
        payment_type = request.form.get("payment_type")
        stop_price = request.form.get("stop_price")
        standard_price = request.form.get("standard_price")

        variable_stop_from = request.form.get("variable_stop_from")
        variable_price_from = request.form.get("variable_price_from")
        variable_stop_to = request.form.get("variable_stop_to")
        variable_price_to = request.form.get("variable_price_to")

        day_price = request.form.get("day_price")

        #bank information
        bank = request.form.get("bank")
        name = request.form.get("name")
        account = request.form.get("account")
        bank_sort_code = request.form.get("bank_sort_code")
        ref = request.form.get("ref")

        #bonus information
        bonus = request.form.get("bonus")
        bonus_after_stop = request.form.get("bonus_after_stop")
        stop_no = request.form.get("stop_no")
        bonus_price = request.form.get("bonus_price")

        #education information
        completed_education = request.form.get("completed_education")
        university = request.form.get("university")
        date_graduated = request.form.get("date_graduated")

        #emergency contact information 1
        full_name_1 = request.form.get("full_name_1")
        full_address_1 = request.form.get("full_address_1")
        contact_1 = request.form.get("contact_1")
        relation_1 = request.form.get("relation_1")

        #emergency contact information 2
        full_name_2 = request.form.get("full_name_2")
        full_address_2 = request.form.get("full_address_2")
        contact_2 = request.form.get("contact_2")
        relation_2 = request.form.get("relation_2")

        #deduction information
        tree_data = json.loads(request.form.get("tree_data", "[]"))

        #csp company name
        csp = request.form.get("csp")

        #documents
        uploaded_files = request.files

        c = None
        con = None

        try:
            con = get_db()
            c = con.cursor()
            c.execute("""INSERT INTO driver_list (company, first_name, last_name, work_address, address_1, address_2, contact_no, city, postcode, email, dbs_check, driving_license, license_expire_date, date_of_birth, payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bank_name, name, account_no, sort_code, ref, bonus, bonus_after_stop, stop_no, bonus_price, education, university, date_graduated, e_full_name_1, e_full_address_1, e_contact_1, e_relation_1, e_full_name_2, e_full_address_2, e_contact_2, e_relation_2, deduction, status, datetime, changes_datetime, csp_company) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Active', NOW(), NOW(), %s)""",(company, first_name, last_name, work_address, address_1, address_2, contact_no, city_address, postcode_address, email_address, dbs_check, driving_license, license_expire_date, date_of_birth, payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bank, name, account, bank_sort_code, ref, bonus, bonus_after_stop, stop_no, bonus_price, completed_education, university, date_graduated, full_name_1, full_address_1, contact_1, relation_1, full_name_2, full_address_2, contact_2, relation_2, Json(tree_data), csp),)

            driver_id = c.fetchone()[0]

            file_data = {}

            for i in range(1, 5):
                slot_key = f"file_{i}"

                file = uploaded_files.get(slot_key)

                document_type = request.form.get(f"doc_{i}_type")
                if file and file.filename:
                    file_data[f"file_{i}"] = document_type
                    file_data[f"file_{i}_doc"] = psycopg2.Binary(file.read())
                else:
                    file_data[f"file_{i}"] = None
                    file_data[f"file_{i}_doc"] = None

            i = 1

            for slot_key, file in uploaded_files.items():
                if not file or not file.filename:
                    continue

                if i > 4:
                    break

                file_data[f"file_{i}"] = slot_key
                file_data[f"file_{i}_doc"] = psycopg2.Binary(file.read())

                i += 1

            c.execute("""UPDATE driver_list SET file_1 = %s, file_1_doc = %s, file_2 = %s, file_2_doc = %s, file_3 = %s, file_3_doc = %s, file_4 = %s, file_4_doc = %s WHERE id = %s""",(file_data["file_1"], file_data["file_1_doc"], file_data["file_2"], file_data["file_2_doc"], file_data["file_3"], file_data["file_3_doc"], file_data["file_4"], file_data["file_4_doc"], driver_id),)

            con.commit()
            return jsonify({"status": "success", "message": "Driver information processed successfully"}), 200
        except Exception as e:
            if con:
                con.rollback()
            app.logger.exception("Database error while processing driver submission")
            return jsonify({"status": "error", "message": str(e)}), 500
        finally:
            if c:
                c.close()
            if con:
                con.close()

    except Exception:
        app.logger.exception("Failed to process driver submission")

        return jsonify({"status": "error", "message": "unable to process driver information"}), 500

#get work address and the driver name work for the company
@app.route("/req_dvr_work", methods=["POST"])
def req_driver_workdetails():
    csp = request.form.get("csp")

    if not csp:
        return jsonify({"status": "error"}), 400

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT first_name, last_name, work_address, id, company FROM driver_list WHERE csp_company = %s ORDER BY first_name ASC",(csp,),)

        details = c.fetchall()

        c.execute("""SELECT DISTINCT date FROM planning WHERE csp_company = %s ORDER BY date DESC""",(csp,))

        distinct_date = c.fetchall()

        full_names = []
        work_addresses = []
        comp = []

        if details:
            for f_name, l_name, work, id_num, company in details:
                full_names.append(f"{f_name} {l_name} ({id_num})")
                if work not in work_addresses:
                    work_addresses.append(work)
                if company not in comp:
                    comp.append(company)

        date_list = [row[0].strftime("%Y-%m-%d") for row in distinct_date if row[0] is not None]

        return jsonify({"full_names": full_names, "work_address": work_addresses, "date": date_list, "company": comp}), 200

    except Exception as e:
        if con:
            con.rollback()
        app.logger.exception("Database error while processing getting the req_dvr_work")
        return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#create plan today from yesterday
@app.route("/create_plan_from_yesterday", methods={"POST"})
def create_plan_from_yesterday():
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    today_date = today.strftime("%Y-%m-%d")
    yesterday_date = yesterday.strftime("%Y-%m-%d")

    csp = request.form.get("csp")
    address = request.form.get("address")
    day = request.form.get("day")

    if not csp or not address:
        return jsonify({"error": "No csp data received."})

    if day == "Yesterday":
        date = yesterday_date
    elif day == "Friday":
        friday = today - timedelta(days=3)
        date = friday.strftime("%Y-%m-%d")
    elif day == "Saturday":
        saturday = today - timedelta(days=2)
        date = saturday.strftime("%Y-%m-%d")
    elif day == "Sunday":
        date = yesterday_date

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT date FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s",(today_date, csp, address),)
        check_existance = c.fetchone()
        if check_existance:
            return jsonify({"status": "exists"}), 409
        
        c.execute("""INSERT INTO planning (date, route, csp_company, company, name, work_address, contact_no, driver_id, email, status, insert_time, updated_time) SELECT %s, route, csp_company, company, name, work_address, contact_no, driver_id, email, %s, NOW(), NOW() FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s""",(date, "Pending", yesterday_date, csp, address),)

        con.commit()

        return jsonify({"status": "success"}), 200

    except Exception as e:
        if con:
            con.rollback()
            app.logger.exception("Database error while inserting data for function create_plan_from_yesterday")
            return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#create plan from today to tomorrow
@app.route("/create_plan_from_today", methods={"POST"})
def create_plan_from_today_tomorrow():
    today = datetime.now().date()
    today_date = today.strftime("%Y-%m-%d")

    csp = request.form.get("csp")
    address = request.form.get("address")
    day = request.form.get("day")

    if not csp or not address:
        return jsonify({"error": "No csp data received."})

    if day == "Tomorrow":
        saturday = today + timedelta(days=1)
        date = saturday.strftime("%Y-%m-%d")
    elif day == "Sunday":
        sunday = today + timedelta(days=2)
        date = sunday.strftime("%Y-%m-%d")
    elif day == "Monday":
        monday = today + timedelta(days=3)
        date = monday.strftime("%Y-%m-%d")
    elif day == "Tuesday":
        tuesday = today + timedelta(days=4)
        date = tuesday.strftime("%Y-%m-%d")

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT date FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s",(date, csp, address),)
        check_existance = c.fetchone()
        if check_existance:
            return jsonify({"status": "exists"}), 409
        
        c.execute("""INSERT INTO planning (date, route, csp_company, company, name, work_address, contact_no, driver_id, email, status, insert_time, updated_time) SELECT %s, route, csp_company, company, name, work_address, contact_no, driver_id, email, status = %s, NOW(), NOW() FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s""",(date, "Pending", today_date, csp, address),)

        con.commit()

        return jsonify({"status": "success"}), 200

    except Exception as e:
        if con:
            con.rollback()
            app.logger.exception("Database error while inserting data for function create_plan_from_yesterday")
            return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#create plan between custom dates
@app.route("/plan_custom_dates", methods={"POST"})
def planning_custom_dates():
    today = datetime.now().date()
    today_date = today.strftime("%Y-%m-%d")

    csp = request.form.get("csp")
    address = request.form.get("address")
    date_from = request.form.get("from_date")
    date_to = request.form.get("to_date")

    if not csp or not address:
        return jsonify({"error": "No csp data received."})

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT date FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s",(date_to, csp, address),)
        check_existance = c.fetchone()
        if check_existance:
            return jsonify({"status": "exists"}), 409
        
        c.execute("""INSERT INTO planning (date, route, csp_company, company, name, work_address, contact_no, driver_id, email, status, insert_time, updated_time) SELECT %s, route, csp_company, company, name, work_address, contact_no, driver_id, email, %s, NOW(), NOW() FROM planning WHERE date = %s AND csp_company = %s AND work_address = %s""",(date_to, "Pending", date_from, csp, address),)

        con.commit()

        return jsonify({"status": "success"}), 200

    except Exception as e:
        if con:
            con.rollback()
            app.logger.exception("Database error while inserting data for function plan_custom_dates")
            return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#plan individual driver
@app.route("/plan_individual_driver", methods={"POST"})
def plan_individual_driver():
    today = datetime.now().date()
    today_date = today.strftime("%Y-%m-%d")

    csp = request.form.get("csp")
    address = request.form.get("address")
    date_work = request.form.get("date_work")
    person_work = request.form.get("person_work")
    driver_id = request.form.get("driver_id")

    if not csp or not address or not date_work or not person_work or not driver_id:
        return jsonify({"error": "No csp data received."})

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT date, name, work_address FROM planning WHERE date = %s AND name = %s AND csp_company = %s AND work_address = %s",(date_work, person_work, csp, address),)
        check_existance = c.fetchone()
        if check_existance:
            return jsonify({"status": "exists"}), 409

        c.execute("SELECT contact_no, email FROM driver_list WHERE id=%s",(driver_id,),)
        get_id_info = c.fetchone()

        contact_no = ''
        email = ''

        if get_id_info:
            contact_no = get_id_info[0]
            email = get_id_info[1]
        
        c.execute("""INSERT INTO planning (date, route, company, name, work_address, contact_no, driver_id, email, status, insert_time, updated_time) VALUES (%s, "", %s, %s, %s, %s, %s, %s, "Pending", NOW(), NOW())""",(date_work, csp, person_work, address, contact_no, driver_id, email))

        con.commit()

        return jsonify({"status": "success"}), 200

    except Exception as e:
        if con:
            con.rollback()
            app.logger.exception("Database error while inserting data for function plan_individual_driver")
            return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#remove drivers from csp
@app.route("/remove_driver", methods=["POST"])
def remove_driver():
    caseId = request.form.get("id")

    if not caseId:
        return jsonify({"status": "error"}), 400

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("DELETE FROM driver_list WHERE id=%s",(caseId,))
        no_of_del = c.rowcount

        if no_of_del == 0:
            print("No rows deleted from romove_driver function")

        con.commit()

        return jsonify({"status": "success."}), 200
    except Exception as e:
        if con:
            con.rollback()
        app.logger.exception("Database error while executine func remove_driver")
        return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#insert drivers into treeview2
@app.route("/insert_drivers_treeview2", methods=["POST"])
def insert_drivers_treeview2():
    csp = request.form.get("csp")
    company = request.form.get("company")

    if not csp or not company:
        return jsonify({"status": "error"}), 400

    c = None
    con = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT id, first_name, last_name, work_address, address_1, address_2, payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bonus, bonus_after_stop, stop_no, bonus_price, deduction, status FROM driver_list WHERE company=%s AND csp_company = %s",(company, csp),)

        driver_info = c.fetchall()

        drivers = []

        if driver_info:
            for ids, first_name, last_name, work_address, address1, address2, payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bonus, bonus_after_stop, stop_no, bonus_price, deduction, status in driver_info:

                amount = 0.00
                bonus_amount = 0.00

                if (payment_type or "").title() == 'Day Rate':
                    amount = float(day_price or 0)
                elif (payment_type or "").title() == 'Stop Rate':
                    if (stop_price or "").title() == 'Standard':
                        amount = float(standard_price or 0)
                    elif (stop_price or "").title() == 'Variable':
                        amount = float(variable_price_from or 0)

                if bonus == '1' and bonus_after_stop == '1':
                    bonus_amount = float(bonus_price)
                    amount += bonus_amount
                elif bonus == '1' and bonus_after_stop in ('', '0'):
                    bonus_amount = float(bonus_price)
                    amount += float(bonus_price)
                elif str(bonus) == '0':
                    bonus_amount = 0.00

                total_deduction = Decimal("0.00")

                if deduction:

                    if isinstance(deduction, str):
                        deduction = json.loads(deduction)

                    total_deduction = sum((Decimal(str(item.get("amount") or 0)) for item in (deduction or [])), Decimal("0.00"))

                    final_amount = Decimal(str(amount)) - total_deduction
                else:
                    final_amount = amount

                driver = {
                    "id": ids,
                    "first_name": first_name,
                    "last_name": last_name,
                    "work_address": " ".join(str(part) for part in (work_address, address1, address2) if part),
                    "stop": '0',
                    "wages": f"{final_amount:.2f}",
                    "bonus": f"{bonus_amount:.2f}",
                    "deduction": f"{total_deduction:.2f}",
                    "status": status
                }

                drivers.append(driver)

            return jsonify({
                "status": "success",
                "drivers": drivers
            }), 200
        else:
            return jsonify({"status": "error"}), 404

    except Exception:
        if con:
            con.rollback()
        app.logger.exception("Database error causing while processing insert_drivers_treeview2")
        print("Database error causing while processing insert_drivers_treeview2")
        return jsonify({"status": "error", "message": "Unable to retrieve driver information"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#get files to download
@app.route("/download_driver_document", methods=["POST"])
def download_documents():
    driver_id = request.form.get("driver_id")
    slot = request.form.get("slot")

    if not driver_id or slot in ("1", "2", "3", "4"):
        return jsonify({"status": "error", "message": "Invalid request"}), 400

    con = None
    c = None

    column = f"file_{slot}_doc"

    try:
        con = get_db()
        c = con.cursor()
        c.execute(f"SELECT {column} FROM driver_list WHERE id = %s",(driver_id,))

        row = c.fetchone()

        if not row or row[0] is None:
            return jsonify({"status": "error", "message": "Document not found"}), 404

        file_bytes = bytes(row[0])

        return send_file(BytesIO(file_bytes), as_attachment=True, download_name=f"driver_{driver_id}_document_{slot}.bin", mimetype="application/octet-stream")
    except Exception:
        app.logger.exception("Error downloading driver document")

        return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

#get driver details to show in toplevel from treeview for driver info changes.
@app.route("/get_driver_details", methods=["POST"])
def get_driver_details():
    driver_id = request.form.get("id")

    if not driver_id:
        return jsonify({"status": "error"}), 400
    
    con = None
    c = None

    try:
        con = get_db()
        c = con.cursor()
        c.execute("SELECT payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bonus, bonus_after_stop, stop_no, bonus_price, deduction, first_name, last_name, address_1, address_2, contact_no, city, postcode, email, dbs_check, driver_license, license_expire_date, date_of_birth, bank_name, name, account_no, sort_code, ref, education, university, date_graduated, e_full_name_1, e_full_address_1, e_contact_1, e_relation_1, e_full_name_2, e_full_address_2, e_contact_2, e_relation_2, file_1, file_1_doc, file_2, file_2_doc, file_3, file_3_doc, file_4, file_4_doc, status FROM driver_list WHERE id=%s",(driver_id,))

        d_details = c.fetchone()

        documents = {}

        if d_details is None:
            return jsonify({"status": "error", "message": "Driver not found"}), 404

        if d_details:
            for i in range(4):
                document_type = d_details[41 + (i * 2)]
                document_file = d_details[42 + (i * 2)]

                if document_file is not None:
                    documents[f"doc_{i + 1}"] = {
                        "document_type": document_type,
                        "available": True
                    }
        deduction = d_details[12] or []

        if isinstance(deduction, str):
            deduction = json.loads(deduction)

        c.execute("SELECT stop_complete, stop_return, wage, dispute FROM planning WHERE driver_id=%s",(driver_id))

        total_calc = c.fetchall()

        total_stop = 0
        total_return = 0
        total_wage = 0.00
        total_dispute = 0
        score = 0

        if total_calc:
            for complete, uncomplete, wage, dispute in total_calc:
                if complete:
                    total_stop += int(complete)
                if uncomplete:
                    total_return += int(uncomplete)
                if wage:
                    total_wage += float(wage)
                if dispute:
                    total_dispute += int(dispute)
            if total_stop > 0:
                score = ((total_stop - total_return - total_dispute) / total_stop) * 5
                score = max(0, min(5, score))
                score = round(score)
            else:
                score = 0

        return jsonify({"status": "success",
                        "payment_type": d_details[0],
                        "stop_rate_type": d_details[1],
                        "standard_rate": d_details[2],
                        "variable_stop_from": d_details[3],
                        "variable_price_from": d_details[4],
                        "variable_stop_to": d_details[5],
                        "variable_price_to": d_details[6],
                        "day_rate": d_details[7],
                        "bonus": d_details[8],
                        "bonus_after_stop": d_details[9],
                        "stop_no": d_details[10],
                        "bonus_price": d_details[11],
                        "deduction": deduction,
                        "first_name": d_details[13],
                        "last_name": d_details[14],
                        "address_1": d_details[15],
                        "address_2": d_details[16],
                        "contact_no": d_details[17],
                        "city": d_details[18],
                        "postcode": d_details[19],
                        "email": d_details[20],
                        "dbs_check": d_details[21],
                        "driver_license": d_details[22],
                        "expire_date": d_details[23],
                        "date_of_birth": d_details[24],
                        "bank_name": d_details[25],
                        "name": d_details[26],
                        "account_no": d_details[27],
                        "sort_code": d_details[28],
                        "ref": d_details[29],
                        "education": d_details[30],
                        "university": d_details[31],
                        "date_graduated": d_details[32],
                        "e_ful_name_1": d_details[33],
                        "e_full_address": d_details[34],
                        "e_contact_1": d_details[35],
                        "e_relation_1": d_details[36],
                        "e_full_name_2": d_details[37],
                        "e_full_address_2": d_details[38],
                        "e_contact_2": d_details[39],
                        "e_relation_2": d_details[40],
                        "status": d_details[49],
                        "score": score,
                        "total_stops": total_stop,
                        "total_paid": f"£{total_wage}",
                        "total_return": total_return,
                        "total_dispute": total_dispute,
                        "documents": documents}), 200
    except Exception:
        app.logger.exception("Database Error")
        if con:
            con.rollback()
        return jsonify({"status": "error"}), 500
    finally:
        if c:
            c.close()
        if con:
            con.close()

@app.route("/update_driver", methods=["POST"])
def update_driver():
    try:
        #driver personal information
        ids = request.form.get("driver_id")
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        address_1 = request.form.get("address_1")
        address_2 = request.form.get("address_2")
        contact_no = request.form.get("contact_no")
        city_address = request.form.get("city_address")
        postcode_address = request.form.get("postcode_address")
        email_address = request.form.get("email_address")

        #driver documnent information
        dbs_check = request.form.get("dbs_check")
        driving_license = request.form.get("driving_licence")
        license_expire_date = request.form.get("licence_expire_date")
        date_of_birth = request.form.get("date_of_birth")

        #payment information
        payment_type = request.form.get("payment_type")
        stop_price = request.form.get("stop_price")
        standard_price = request.form.get("standard_price")

        variable_stop_from = request.form.get("variable_stop_from")
        variable_price_from = request.form.get("variable_price_from")
        variable_stop_to = request.form.get("variable_stop_to")
        variable_price_to = request.form.get("variable_price_to")

        day_price = request.form.get("day_price")

        #bank information
        bank = request.form.get("bank")
        name = request.form.get("name")
        account = request.form.get("account")
        bank_sort_code = request.form.get("bank_sort_code")
        ref = request.form.get("ref")

        #bonus information
        bonus = request.form.get("bonus")
        bonus_after_stop = request.form.get("bonus_after_stop")
        stop_no = request.form.get("stop_no")
        bonus_price = request.form.get("bonus_price")

        #education information
        completed_education = request.form.get("completed_education")
        university = request.form.get("university")
        date_graduated = request.form.get("date_graduated")

        #emergency contact information 1
        full_name_1 = request.form.get("full_name_1")
        full_address_1 = request.form.get("full_address_1")
        contact_1 = request.form.get("contact_1")
        relation_1 = request.form.get("relation_1")

        #emergency contact information 2
        full_name_2 = request.form.get("full_name_2")
        full_address_2 = request.form.get("full_address_2")
        contact_2 = request.form.get("contact_2")
        relation_2 = request.form.get("relation_2")

        #deduction information
        tree_data = json.loads(request.form.get("tree_data", "[]"))

        #driver status
        driver_status = request.form.get("status")

        #documents
        uploaded_files = request.files

        c = None
        con = None

        try:
            con = get_db()
            c = con.cursor()
            c.execute("""UPDATE driver_list SET first_name=%s, last_name=%s, address_1=%s, address_2=%s, contact_no=%s, city=%s, postcode=%s, email=%s, dbs_check=%s, driving_license=%s, license_expire_date=%s, date_of_birth=%s, payment_type=%s, stop_price=%s, standard_price=%s, variable_stop_from=%s, variable_price_from=%s, variable_stop_to=%s, variable_price_to=%s, day_price=%s, bank_name=%s, name=%s, account_no=%s, sort_code=%s, ref=%s, bonus=%s, bonus_after_stop=%s, stop_no=%s, bonus_price=%s, education=%s, university=%s, date_graduated=%s, e_full_name_1=%s, e_full_address_1=%s, e_contact_1=%s, e_relation_1=%s, e_full_name_2=%s, e_full_address_2=%s, e_contact_2=%s, e_relation_2=%s, deduction=%s, status=%s, changes_datetime=NOW() WHERE id=%s""",(first_name, last_name, address_1, address_2, contact_no, city_address, postcode_address, email_address, dbs_check, driving_license, license_expire_date, date_of_birth, payment_type, stop_price, standard_price, variable_stop_from, variable_price_from, variable_stop_to, variable_price_to, day_price, bank, name, account, bank_sort_code, ref, bonus, bonus_after_stop, stop_no, bonus_price, completed_education, university, date_graduated, full_name_1, full_address_1, contact_1, relation_1, full_name_2, full_address_2, contact_2, relation_2, Json(tree_data), driver_status, ids),)

            driver_id = c.fetchone()[0]

            file_data = {}

            for i in range(1, 5):
                slot_key = f"file_{i}"

                file = uploaded_files.get(slot_key)

                document_type = request.form.get(f"doc_{i}_type")
                if file and file.filename:
                    file_data[f"file_{i}"] = document_type
                    file_data[f"file_{i}_doc"] = psycopg2.Binary(file.read())
                else:
                    file_data[f"file_{i}"] = None
                    file_data[f"file_{i}_doc"] = None

            i = 1

            for slot_key, file in uploaded_files.items():
                if not file or not file.filename:
                    continue

                if i > 4:
                    break

                file_data[f"file_{i}"] = slot_key
                file_data[f"file_{i}_doc"] = psycopg2.Binary(file.read())

                i += 1

            c.execute("""UPDATE driver_list SET file_1 = %s, file_1_doc = %s, file_2 = %s, file_2_doc = %s, file_3 = %s, file_3_doc = %s, file_4 = %s, file_4_doc = %s WHERE id = %s""",(file_data["file_1"], file_data["file_1_doc"], file_data["file_2"], file_data["file_2_doc"], file_data["file_3"], file_data["file_3_doc"], file_data["file_4"], file_data["file_4_doc"], driver_id),)

            con.commit()
            return jsonify({"status": "success", "message": "Driver information processed successfully"}), 200
        except Exception as e:
            if con:
                con.rollback()
            app.logger.exception("Database error while processing driver submission")
            return jsonify({"status": "error", "message": str(e)}), 500
        finally:
            if c:
                c.close()
            if con:
                con.close()

    except Exception:
        app.logger.exception("Failed to process driver submission")

        return jsonify({"status": "error", "message": "unable to process driver information"}), 500
                

if __name__ == "__main__":
    app.run(port=5000, debug=True)