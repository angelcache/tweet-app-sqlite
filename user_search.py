import re
import tkinter as tk
from tkinter import messagebox
from tkinter import simpledialog

from utils import normalize_string
from queries import Backend

class UserSearchFrame(tk.Frame):
    def __init__(self, current_database, current_user_id, master=None):
        super().__init__(master)
        self.master = master
        self.configure(bg="#edf2fb")

        # define widget variables
        self.search_entry = None 
        self.search_button = None
        self.follow_button = None

        # variables used for search + tweet pagination
        self.search_page_size = 5
        self.search_current_page = 1
        self.total_items = 0

        self.tweet_page_size = 3
        self.tweet_current_page = 1
        self.total_tweets = 0
        
        # labels for displaying user info   
        self.user_name_label = None
        self.user_tweets_count_label = None
        self.user_followers_count_label = None
        self.user_following_count_label = None
        self.tweet_listbox = None


        # shared variables
        self.results = []
        self.current_user_id = current_user_id

        self.backend = Backend(current_database)
        self.create_widgets()


    def create_info_label(self, frame, text):
        enclosed_frame = tk.Frame(frame)
        enclosed_frame.pack(pady=0)
        label = tk.Label(enclosed_frame, text=text, bg="#edf2fb")
        label.pack(side=tk.LEFT)
        data_label = tk.Label(enclosed_frame, text="Search to view user info", bg="#edf2fb")
        data_label.pack(side=tk.RIGHT)
        return data_label

    def create_widgets(self):
        tweet_label = tk.Label(self, text="User Search", font=("Arial", 16), fg="#03396c", bg="#edf2fb")
        tweet_label.pack(pady=10)

        # Search Box Group
        search_frame = tk.Frame(self)
        search_frame.pack(pady=5)
        # set color of the frame
        search_frame.configure(bg="#edf2fb")
        
        # top label
        search_label = tk.Label(search_frame, text="Search Users:", bg="#edf2fb")
        search_label.pack()

        # search entry
        # search_bar_with_button = tk.Frame(search_frame)
        # search_bar_with_button.pack(side=tk.LEFT)
        

        self.search_entry = tk.Entry(search_frame)
        self.search_entry.config(width=40)  # longer search entry
        self.search_entry.pack(side=tk.LEFT, padx=5)


        # Search Button
        self.search_button = tk.Button(search_frame, text="Search", bg="#b3dee2", command=self.search_button_click)
        self.search_button.pack(side=tk.RIGHT, padx=5)
        # list box

        result_frame = tk.Frame(self, bg="#edf2fb")
        result_frame.pack(pady=0)
        self.user_listbox = tk.Listbox(result_frame, selectmode="single", width=50, height=5)
        self.user_listbox.pack()
        self.user_listbox.bind("<<ListboxSelect>>", self.display_user_info)
        self.user_back_button = tk.Button(result_frame, text="Back", command=self.back_button_click, bg="#daeaf6", state=tk.DISABLED)
        self.user_back_button.pack(side=tk.LEFT, padx=5)
        self.user_next_button = tk.Button(result_frame, text="Next", command=self.next_button_click, bg="#daeaf6", state=tk.DISABLED)  # allows user to see next 5 users
        self.user_next_button.pack(side=tk.LEFT, padx=5)  

        user_result_frame = tk.Frame(self, bg="#edf2fb")
        user_result_frame.pack(pady=10)
        
        user_info_frame = tk.Frame(user_result_frame, bg="#edf2fb")
        user_info_frame.pack(side=tk.LEFT, padx=5)


        self.user_name_label = self.create_info_label(user_info_frame, "User Name")
        self.user_tweets_count_label = self.create_info_label(user_info_frame, "Tweets Count")
        self.user_followers_count_label = self.create_info_label(user_info_frame, "Followers Count")
        self.user_following_count_label = self.create_info_label(user_info_frame, "Following Count")

        # List box: instantiate list box
        self.tweet_listbox = tk.Listbox(user_info_frame, selectmode="single", width=50, height=3)
        self.tweet_listbox.pack()
        self.tweet_back_button = tk.Button(user_info_frame, text="Back", command=self.tweet_back_button, bg="#daeaf6", state=tk.DISABLED)
        self.tweet_back_button.pack(side=tk.LEFT, padx=5)
        self.tweet_next_button = tk.Button(user_info_frame, text="Next", command=self.tweet_next_button, bg="#daeaf6", state=tk.DISABLED)  # allows user to see next 3 tweets
        self.tweet_next_button.pack(side=tk.LEFT, padx=5)

        self.follow_button = tk.Button(user_info_frame, text="Follow", bg="#b3dee2", state=tk.DISABLED, command=self.follow_button_click)
        self.follow_button.pack(side=tk.RIGHT, padx=5)

    # ensures that the user page is disabled / enabled based on current page
    def update_users_pagination_buttons(self):
        if self.search_current_page == 1:
            self.user_back_button.config(state=tk.DISABLED)
        else:
            self.user_back_button.config(state=tk.NORMAL)

        if self.search_current_page * self.search_page_size >= self.total_items: # checking if page is last one
            self.user_next_button.config(state=tk.DISABLED)
        else:
            self.user_next_button.config(state=tk.NORMAL)

    # ensures that the user page is disabled / enabled based on current page
    def update_tweet_pagination_buttons(self):
        if self.current_tweet_page == 1:
            self.tweet_back_button.config(state=tk.DISABLED)
        else:
            self.tweet_back_button.config(state=tk.NORMAL)
        
        if self.current_tweet_page * self.tweet_page_size >= self.total_tweets:
            self.tweet_next_button.config(state=tk.DISABLED)
        else:
            self.tweet_next_button.config(state=tk.NORMAL)

    # goes back one page of users
    def back_button_click(self):
        self.search_current_page -= 1
        self.update_users_pagination_buttons()
        self.results = self.backend.get_users(self.search_entry.get(), self.search_current_page, self.search_page_size)
        self.display_users()

    # goes to the next page of users
    def next_button_click(self):
        self.search_current_page += 1
        self.update_users_pagination_buttons()
        self.results = self.backend.get_users(self.search_entry.get(), self.search_current_page, self.search_page_size)
        self.display_users()

    # goes back one page of tweets
    def tweet_back_button(self):
        if self.user_listbox.curselection():  # Check if a user is selected
            self.current_tweet_page -= 1
            self.update_tweet_pagination_buttons()
            selected_user = self.results[self.user_listbox.curselection()[0]]
            tweets = self.backend.get_tweets_by_user(selected_user["id"], self.current_tweet_page, self.tweet_page_size)
            self.display_tweets(tweets)
        else:
            messagebox.showinfo("No User Selected", "Please select a user to view their tweets.")
    
    # goes to next page of tweets
    def tweet_next_button(self):
        if self.user_listbox.curselection():  # Check if a user is selected
            self.current_tweet_page += 1
            self.update_tweet_pagination_buttons()
            selected_user = self.results[self.user_listbox.curselection()[0]]
            tweets = self.backend.get_tweets_by_user(selected_user["id"], self.current_tweet_page, self.tweet_page_size)
            self.display_tweets(tweets)
        else:
            # Handle the case where no user is selected
            messagebox.showinfo("No User Selected", "Please select a user to view their tweets.")  

    def throw_error(self, message):
        messagebox.showerror("Error", message)


    def set_searching_state(self, state=True):
        if state:
            self.search_entry.config(state=tk.NORMAL)
            self.search_button.config(state=tk.NORMAL)
            self.user_listbox.config(state=tk.NORMAL)
        else:
            self.search_entry.config(state=tk.DISABLED)
            self.search_button.config(state=tk.DISABLED)
            self.user_listbox.config(state=tk.DISABLED)

    def display_users(self):
        users = self.results
        self.user_listbox.delete(0, tk.END)
        for user in users:
            self.user_listbox.insert(tk.END, self.backend.format_user_as_string(user))
        
    def search_button_click(self):

        if self.search_entry is None:
            self.throw_error("Please enter a search term")
            return

        search_term = self.search_entry.get()
        search_term = normalize_string(search_term)

        self.set_searching_state(False)
        
        if search_term == "":
            self.throw_error("Please enter a search term")
            self.set_searching_state(True)
            return
        
        self.search_current_page = 1  # Reset to the first page when a new search is performed
        self.total_items = self.backend.get_total_users(search_term)  # Get total users for this search
        self.update_users_pagination_buttons()

        # Pass current_page and page_size to get_users
        self.results = self.backend.get_users(search_term, self.search_current_page, self.search_page_size)  
        self.set_searching_state(True)

        self.display_users()


    def display_user_info(self, event):
        if not self.user_listbox.curselection():
            # ignore all false triggers
            return 
        self.set_searching_state(False)
        selected_user = self.results[self.user_listbox.curselection()[0]]

        self.current_tweet_page = 1
        self.total_tweets = self.backend.count_tweets_by_user(selected_user["id"])
        self.update_tweet_pagination_buttons()

        tweets = self.backend.get_tweets_by_user(selected_user["id"], self.current_tweet_page, self.tweet_page_size) 

        populated_user = self.backend.populate_user(selected_user)

        self.user_name_label.config(text=populated_user["name"])
        self.user_tweets_count_label.config(text=str(populated_user["tweet_count"]))
        self.user_followers_count_label.config(text=str(populated_user["followers_count"]))
        self.user_following_count_label.config(text=str(populated_user["following_count"]))

        self.display_tweets(tweets)  # Call display_tweets to update the listbox

        if self.backend.is_following(self.current_user_id, selected_user["id"]):
            self.follow_button.config(state=tk.DISABLED)
            self.follow_button.config(text="Following")
        else:
            self.follow_button.config(state=tk.NORMAL)
            self.follow_button.config(text="Follow")

        self.set_searching_state(True)

    def display_tweets(self, tweets):
        """Updates the tweet listbox with the given tweets."""
        self.tweet_listbox.delete(0, tk.END)
        for tweet in tweets:
            self.tweet_listbox.insert(tk.END, self.backend.format_tweet_as_string(tweet))


    def follow_button_click(self):
        if not self.user_listbox.curselection():
            # ignore all false triggers
            return 
        self.set_searching_state(False)
        user_id = self.results[self.user_listbox.curselection()[0]]["id"]

        self.backend.follow_user(self.current_user_id, user_id)
        self.follow_button.config(state=tk.DISABLED)
        self.follow_button.config(text="Following")
        self.set_searching_state(True)

# Debugging the user search frame
if __name__ == "__main__":

    root = tk.Tk()
    root.geometry("510x400")
    root.title("User Search")
    app = UserSearchFrame("prj-sample.db", 2, master=root)
    app.pack(fill="both", expand=True)
    root.mainloop()