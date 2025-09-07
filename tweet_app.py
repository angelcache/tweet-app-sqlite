# Combines login/feed/searches
import tkinter as tk ## For GUI elements
from tkinter import CENTER, NO, RIGHT, W, Y, ttk ## For GUI elements
from tkinter import messagebox ## Allows for message boxes
import sys ## To access an argument from the command line
import sqlite3 ## To use database
import re
import os
from tweets_feed import TweetFrame
from user_search import UserSearchFrame
from list_followers import ListFollowersFrame

# DEFINE GLOBAL VARIABLE FOR THE DATABASE AND FEED FRAME
current_database = None
feed_frame = None
user_search_frame = None
list_followers_frame = None

# GOES TO HOME SCREEN
def openApp(userIndex):
    global feed_frame
    global user_search_frame
    global list_followers_frame

    # CHECKS THAT THE ARGUMENT SENT IS A NUMBER
    try: 
         if not str(userIndex).isdigit():
            raise Exception("User id must be an integer")
    except Exception as error:
        print(error)
        sys.exit(1)

    hide(login_index)
    hide(register_index)
    
    # CLEARS PREVIOUS FEED FRAME REFERENCE
    if feed_frame is not None:
        feed_frame.destroy()
        feed_frame = None 

    # CLEARS PREVIOUS USER SEARCH FRAME REFERENCE
    if user_search_frame is not None:
        user_search_frame.destroy()
        user_search_frame = None
    
    # CLEARS PREVIOUS FEED FRAME REFERENCE
    if list_followers_frame is not None:
        list_followers_frame.destroy()
        list_followers_frame = None
    
    # GENERATING THE FRAMES CONTENT AND PASSING USERINDEX + CURRENT DATABASE
    feed_frame = TweetFrame(current_database, userIndex, python_twitter) 
    user_search_frame = UserSearchFrame(current_database, userIndex, python_twitter)
    list_followers_frame = ListFollowersFrame(current_database, userIndex, master=python_twitter)

    if feed_index >= len(python_twitter.tabs()):
        python_twitter.add(feed_frame, text="Tweet Feed")

    if user_search_index >= len(python_twitter.tabs()):
        python_twitter.add(user_search_frame, text="User Search")

    if list_followers_index >= len(python_twitter.tabs()):
        python_twitter.add(list_followers_frame, text="List Followers")

    # ADD LOG OUT BUTTON TO FRAMES
    tweet_logout_button = tk.Button(feed_frame, text="Log out", command=logout)
    tweet_logout_button.place(relx=1.0, rely=0.0, anchor="ne")

    search_logout_button = tk.Button(user_search_frame, text="Log out", command=logout)
    search_logout_button.place(relx=1.0, rely=0.0, anchor="ne")

    lists_logout_button = tk.Button(list_followers_frame, text="Log out", command=logout)
    lists_logout_button.place(relx=1.0, rely=0.0, anchor="ne")

    select(feed_index)
    print("Logged in as User " + str(userIndex))


# CONNECT TO DATABASE
def create_connection():
    global current_database

    try:
        if len(sys.argv) <= 1: 
            raise ValueError('No database has been provided')
        
        # ASSIGN DATABASE PATH TO GLOBAL VARIABLE
        current_database = sys.argv[1]

        if not os.path.exists(sys.argv[1]):
            raise FileNotFoundError(f"Database file '{sys.argv[1]}' does not exist in the current folder.")

        return sqlite3.connect(sys.argv[1])
    except Exception as error: 
        print(error)
        sys.exit(1)

# INITIALIZES DATABASE IF NECCESSARY
def initialize_database(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS users (usr int,name text,email text,phone int,pwd text,primary key (usr))")
        db.execute("CREATE TABLE IF NOT EXISTS follows (flwer int,flwee int,start_date  date,primary key (flwer,flwee),foreign key (flwer) references users(usr) ON DELETE CASCADE,foreign key (flwee) references users(usr) ON DELETE CASCADE)")
        db.execute("CREATE TABLE IF NOT EXISTS lists (owner_id int,lname text,PRIMARY KEY (owner_id, lname),FOREIGN KEY (owner_id) REFERENCES users(usr) ON DELETE CASCADE)")
        db.execute("CREATE TABLE IF NOT EXISTS include (owner_id int,lname text,tid int,PRIMARY KEY (owner_id, lname, tid),FOREIGN KEY (owner_id, lname) REFERENCES lists(owner_id, lname) ON DELETE CASCADE,FOREIGN KEY (tid) REFERENCES tweets(tid) ON DELETE CASCADE)")
        db.execute("CREATE TABLE IF NOT EXISTS tweets (tid int, writer_id int,text text, tdate date, ttime time,replyto_tid int,PRIMARY KEY (tid), FOREIGN KEY (writer_id) REFERENCES users(usr) ON DELETE CASCADE,FOREIGN KEY (replyto_tid) REFERENCES tweets(tid) ON DELETE CASCADE)")
        db.execute("CREATE TABLE IF NOT EXISTS retweets (tid int,retweeter_id int, writer_id int, spam int,rdate date, PRIMARY KEY (tid, retweeter_id),FOREIGN KEY (tid) REFERENCES tweets(tid) ON DELETE CASCADE,FOREIGN KEY (retweeter_id) REFERENCES users(usr) ON DELETE CASCADE,FOREIGN KEY (writer_id) REFERENCES users(usr) ON DELETE CASCADE)")
        db.execute("CREATE TABLE IF NOT EXISTS hashtag_mentions(tid int, term text, PRIMARY KEY (tid, term), FOREIGN KEY (tid) REFERENCES tweets(tid) ON DELETE CASCADE)")

# REGISTER
def register():
    # GET USER ENTRIES
    pwd = pwd_entry_register.get().strip()
    email = email_entry_register.get().strip()
    phone = phone_entry_register.get().strip()
    name = name_entry_register.get().strip()

    # CHECKS INPUTS
    if not pwd or not email or not phone or not name: ## Fields cannot be null
        messagebox.showerror("Error", "All fields are required!")
        return

    # CHECKS IF EMAIL IS VALID
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        messagebox.showerror("Error", "Email has an improper format. Please fix")
        return

    # CHECKS IF EMAIL ALREADY ATTACHED TO AN ACCOUNT
    db=create_connection()
    cursor=db.cursor()
    cursor.execute('SELECT email FROM users WHERE email = ?', (email,)) ## Query is parameterized and thus protected from sql injection attacks. 
    if cursor.fetchone() is not None: 
        messagebox.showerror("Error", "Email already linked to an account. Please use a different email.")
        return
    
    
    cursor.execute('SELECT phone FROM users WHERE phone = ?', (phone,)) ## Query is parameterized and thus protected from sql injection attacks. 
    # CHECKS IF PHONE ONLY HAS NUMBERS IN IT
    if not str(phone).isdigit():
        messagebox.showerror("Error", "Phone number must contain only numbers")
        return
    # CHECKS IF PHONE IS 10 DIGITS
    elif len(str(phone)) != 10: 
        messagebox.showerror("Error", "Phone number must have 10 digits") 
        return
    # CHECKS IF PHONE ALREADY ATTACHED TO AN ACCOUNT
    elif cursor.fetchone() is not None:
        messagebox.showerror("Error", "Phone number already linked to an account. Please use a different phone number")
        return
    
    
    try: 
        # LOCKS TABLE DURING REGISTRATION
        cursor.execute("BEGIN EXCLUSIVE")

        # CREATES USER ID FOR USER BY FINDING THE CURRENT LARGEST USER ID AND ADDING 1
        max_usr = cursor.execute('SELECT MAX(usr) FROM users').fetchone()[0] ## Does not include any user input therefore it is safe from sql injection attacks despite not being parameterized. 
        new_usr = max_usr + 1 if max_usr is not None else 1

        # INSERTS VALID USER INTO DATABASE
        cursor.execute("INSERT INTO users (usr, name, email, phone, pwd) VALUES (?, ?, ?, ?, ?)", 
                      (new_usr, name, email, int(phone), pwd)) ## Query is parameterized and thus protected from sql injection attacks. 
        cursor.connection.commit()
        messagebox.showinfo("Success", f"Please remember your username: {new_usr}. Welcome to Python Twitter!!")

    except sqlite3.OperationalError as e:
        print(f"Database error: {e}")
        cursor.connection.rollback() 

    except sqlite3.IntegrityError as e:
        messagebox.showerror("Error", f"Database error: {e}")
        print(f"SQLite error: {e}")
    # CLOSES DATABASE
    finally: 
        db.close()


    # GOES INTO APP
    openApp()


# LOGS IN USER
def login():


    # GETS USER ENTRIES
    usr = usr_entry_login.get().strip()
    pwd = pwd_entry_login.get().strip()


    # CHECKS INPUT AND PREVENTS SQL INJECTION ATTACKS
    if not usr or not pwd:
        messagebox.showerror("Error", "Username and Password are required!")
        return
    elif not usr.isdigit(): 
        messagebox.showerror("Wrong credentials", "Incorrect username or password! Please try again") ## Good hacking prevention since we do not reveal that the username is just numbers!
        return


    # OPENS DATABASE AND CHECKS IF THERE ARE ANY USERS THERE
    db = create_connection()
    try: 
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users")
        if cursor.fetchone() is None:
            raise ValueError("Please register an account with Python Twitter!")
    except ValueError as error: 
        messagebox.showerror(error)
        return ## Does not exit system, allows a user to add their account into the database. 


    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE usr=? AND pwd=?", (int(usr), pwd))
    result = cursor.fetchone() 

    # CHECKS THAT USR AND PWD ARE ON FILE
    if result is not None:
        messagebox.showinfo("Success", "Login successful!")
        # CLOSES DATABASE
        db.close()
        # GOES INTO APP
        openApp(str(usr))
    else:
        # IF WRONG LOGIN, USER CAN TRY AGAIN
        messagebox.showerror("Wrong credentials", "Incorrect username or password! Please try again")
        # CLOSES DATABASE
        db.close()
        return

# SWITCH TO REGISTER SCREEN
def show_register():
    hide(login_index)
    select(register_index)

# SWITCH TO LOGIN SCREEN
def show_login():
    hide(register_index)
    select(login_index)

# LOGS OUT
def logout():
    global feed_frame
    global user_search_frame
    global list_followers_frame

    for num in range(1, len(python_twitter.tabs())):
        hide(num)

    # REMOVE FEED_FRAME FROM NOTEBOOK AND RESET IT
    if feed_frame is not None:
        feed_frame.destroy()
        feed_frame = None
    
    # REMOVE USER_SEARCH FRAME FROM NOTEBOOK AND RESET IT
    if user_search_frame is not None:
        user_search_frame.destroy()
        user_search_frame = None

    # REMOVE LIST_FOLLOWERS FRAME FROM NOTEBOOK AND RESET IT
    if list_followers_frame is not None:
        list_followers_frame.destroy()
        list_followers_frame = None

    # CLEARS THE FIELDS IN LOGIN AND REGISTER
    usr_entry_login.delete(0, tk.END)  
    pwd_entry_login.delete(0, tk.END)
    name_entry_register.delete(0, tk.END)
    email_entry_register.delete(0,tk.END)
    phone_entry_register.delete(0, tk.END)
    pwd_entry_register.delete(0, tk.END)

    select(login_index)

# EXITS PROGRAM WHEN USER WANTS TO 
def python_twitter_exit(): 
    sys.exit(0)

# HIDES TAB FROM DISPLAY
def hide(number):
    python_twitter.hide(number)
    
# SHOWS TAB ON DISPLAY    
def show(my_frame, tab_name):
    python_twitter.add(my_frame, text = tab_name)
    
# SHOWS/NAVIGATES TO FRAME 
def select(number):
    python_twitter.select(number)


# MAKES LAYOUT OF WELCOME SCREEN AND ITS BUTTONS
# INITIALIZES DATABASE
db = create_connection() # Database is not dynamically contructed thus protecting from sql injection attacks. 
initialize_database(db)
db.close()

root = tk.Tk()
root.title("Python Twitter")
root.geometry("510x420")  # Set the window size to 510x400 pixels
root.resizable(False, False)

# MAKES A "NOTEBOOK" WHICH ALLOWS FOR MULTIPLE TABS (such as the Welcome!, Login, Register, Python Twitter...)
python_twitter=ttk.Notebook(root)
python_twitter.pack(fill="both", expand=1) 
login_frame = tk.Frame(python_twitter, width=510, height=420, bg="#edf2fb")
register_frame = tk.Frame(python_twitter, width=510, height=420, bg="#edf2fb")
feed_frame = tk.Frame(python_twitter, width=510, height=420, bg="#edf2fb")
user_search_frame = tk.Frame(python_twitter, width=500, height=420, bg="#edf2fb")
list_followers_frame = tk.Frame(python_twitter, width=500, height=420, bg="#edf2fb")

# CREATES LOGIN LAYOUT, ENTRIES, BUTTONS TO LOGIN AND TO GO TO REGISTER SCREEN
tk.Label(login_frame, text=" Python Twitter", bg="#edf2fb", font=('Arial', 15), fg="#03396c").grid(row=0, column=0)
tk.Label(login_frame, text="Username:", bg="#edf2fb").grid(row=1, column=0)
usr_entry_login = tk.Entry(login_frame)
usr_entry_login.grid(row=1, column=1)

tk.Label(login_frame, text="Password:", bg="#edf2fb").grid(row=2, column=0)
pwd_entry_login = tk.Entry(login_frame, show="*")
pwd_entry_login.grid(row=2, column=1)

login_button = tk.Button(login_frame, text="Login", command=login)
login_button.grid(row=3, column=0, columnspan=2)

register_button = tk.Button(login_frame, text="Don't have an account? Sign Up", command=show_register)
register_button.grid(row=4, column=0, columnspan=2)

login_exit_button = tk.Button(login_frame, text="Exit", command=python_twitter_exit)
login_exit_button.place(relx=1.0, rely=0.0, anchor="ne")



# CREATES REGISTER LAYOUT
tk.Label(register_frame, text=" Python Twitter", bg="#edf2fb", font=('Arial', 15), fg="#03396c").grid(row=0, column=0)

tk.Label(register_frame, text="Name:", bg="#edf2fb").grid(row=1, column=0)
name_entry_register = tk.Entry(register_frame)
name_entry_register.grid(row=1, column=1)

tk.Label(register_frame, text="Email:", bg="#edf2fb").grid(row=2, column=0)
email_entry_register = tk.Entry(register_frame)
email_entry_register.grid(row=2, column=1)

tk.Label(register_frame, text="Phone:", bg="#edf2fb").grid(row=3, column=0)
phone_entry_register = tk.Entry(register_frame)
phone_entry_register.grid(row=3, column=1)

tk.Label(register_frame, text="Password:", bg="#edf2fb").grid(row=4, column=0)
pwd_entry_register = tk.Entry(register_frame, show="*")
pwd_entry_register.grid(row=4, column=1)

# CREATES THE REGISTER BUTTON
register_button = tk.Button(register_frame, text="Sign Up", command=register)
register_button.grid(row=5, column=0, columnspan=2)

login_back_button = tk.Button(register_frame, text="Already have an account? Login", command=show_login)
login_back_button.grid(row=6, column=0, columnspan=2)

register_exit_button = tk.Button(register_frame, text="Exit", command=python_twitter_exit)
register_exit_button.place(relx=1.0, rely=0.0, anchor="ne")


# PUTS LOGIN AND REGISTER FRAMES INTO NOTEBOOK
python_twitter.add(login_frame, text="Login")
python_twitter.add(register_frame, text="Register")


# GIVES AN INDEX TO THE TAB
login_index = 0
register_index = 1
feed_index = 2
user_search_index = 3
list_followers_index = 4


# START WITH LOGIN SCREEN
select(0)
hide(1)


root.mainloop()

# TESTS THAT CODE IS BASED ON: 

# TESTS: database
## Asserts that program will not run if database does not exist in the folder of the project
## Asserts that the program will not run if the database is empty while logging in (the database can be empty when users are registering)
## Asserts that the database has foreign key constraints enabled

# TESTS: buttons working test
## Asserts that when you press "Don't have an account? Sign Up" it goes to the register page.
## Asserts that when you press the "Already have an account? Login" it goes to the login page. 

# TESTS: registration
## Asserts that an email already in the database will not be accepted.
## Asserts that an email must be of the form ___@___.___
## Asserts that a phone number already in the database will not be accepted.
## Asserts that if a phone number is not 10 digits it will not be accepted
## Asserts that if no users are currently registered, the first user that registers will be assigned  user id=1. 
## Asserts that after registering three new users, they will all have differen user ids. 

# TESTS: login
## Asserts that the username must be an integer
## Asserts that the username and password must be in the database and associated with eachother
## Asserts that if nobody is registered, will tell the person logging in that they must create an account. 