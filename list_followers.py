import tkinter as tk
from tkinter import messagebox
import sqlite3

class ListFollowersFrame(tk.Frame):
    def __init__(self, db_file, user_id, master=None):
        super().__init__(master)
        self.master = master
        self.configure(bg="#edf2fb")

        self.db_file = db_file
        self.page = 0
        self.followers_data = []  # Data to store the followers
        self.user_id = user_id  # User ID to fetch their followers

        self.create_widgets()
        self.load_followers()

    def create_widgets(self):
        # Title label
        title_label = tk.Label(self, text="List Followers", font=("Arial", 16), fg="#03396c", bg="#edf2fb")
        title_label.pack(pady=10)

        # Listbox to display followers
        self.listbox = tk.Listbox(self, height=10, width=40, font=("Arial", 12))
        self.listbox.pack(pady=10)

        # Buttons for actions
        button_frame = tk.Frame(self, bg="#edf2fb")
        button_frame.pack(pady=10)

        self.details_button = tk.Button(button_frame, text="View Details", command=self.view_details)
        self.details_button.grid(row=0, column=0, padx=5)

        self.next_button = tk.Button(button_frame, text="Next", command=self.load_more_followers)
        self.next_button.grid(row=0, column=1, padx=5)

    def load_followers(self):
        """Load followers from the database into the listbox."""
        self.followers_data = self.fetch_followers_from_db()
        self.listbox.delete(0, tk.END)  # Clear previous entries
        
        start = self.page * 5
        end = start + 5
        for follower in self.followers_data[start:end]:
            self.listbox.insert(tk.END, follower['name'])

        if end >= len(self.followers_data):
            self.next_button.config(state=tk.DISABLED)
        else:
            self.next_button.config(state=tk.NORMAL)

    def fetch_followers_from_db(self):
        """Fetch followers data from the database."""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT f.flwer, u.name 
            FROM follows f 
            JOIN users u ON f.flwer = u.usr
            WHERE f.flwee = ?
        ''', (self.user_id,))
        followers = cursor.fetchall()
        conn.close()

        followers_data = []
        for follower in followers:
            follower_id, name = follower
            tweets_count = self.fetch_tweets_count(follower_id)
            following_count = self.fetch_following_count(follower_id)
            followers_count = self.fetch_followers_count(follower_id)
            recent_tweets = self.fetch_recent_tweets(follower_id)

            followers_data.append({
                "id": follower_id,
                "name": name,
                "tweets_count": tweets_count,
                "following_count": following_count,
                "followers_count": followers_count,
                "recent_tweets": recent_tweets
            })
        
        return followers_data

    def fetch_tweets_count(self, user_id):
        """Fetch the count of tweets for a given user."""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) 
            FROM tweets 
            WHERE writer_id = ?
        ''', (user_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def fetch_following_count(self, user_id):
        """Fetch the number of users a user is following."""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) 
            FROM follows 
            WHERE flwer = ?
        ''', (user_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def fetch_followers_count(self, user_id):
        """Fetch the number of followers of a user."""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) 
            FROM follows 
            WHERE flwee = ?
        ''', (user_id,))
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def fetch_recent_tweets(self, user_id):
        """Fetch the 3 most recent tweets of a user."""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT text 
            FROM tweets 
            WHERE writer_id = ?
            ORDER BY tdate DESC, ttime DESC
            LIMIT 3
        ''', (user_id,))
        tweets = cursor.fetchall()
        conn.close()

        return [tweet[0] for tweet in tweets]

    def load_more_followers(self):
        """Load the next page of followers."""
        self.page += 1
        self.load_followers()

    def view_details(self):
        """Display details of the selected follower."""
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Please select a follower to view details.")
            return

        index = selection[0] + self.page * 5
        follower = self.followers_data[index]

        # Show follower details in a new popup
        details_window = tk.Toplevel(self)
        details_window.title(f"Details of {follower['name']}")
        details_window.geometry("300x300")
        details_window.configure(bg="#edf2fb")

        # Details
        details = f"""
        Name: {follower['name']}
        Tweets: {follower['tweets_count']}
        Following: {follower['following_count']}
        Followers: {follower['followers_count']}
        Recent Tweets:
        """
        details_label = tk.Label(details_window, text=details, font=("Arial", 12), bg="#edf2fb", justify=tk.LEFT)
        details_label.pack(pady=10)

        # Recent tweets
        for tweet in follower["recent_tweets"]:
            tweet_label = tk.Label(details_window, text=f"- {tweet}", font=("Arial", 10), bg="#edf2fb", anchor="w")
            tweet_label.pack(fill="x")

        # Buttons for actions
        follow_button = tk.Button(details_window, text="Follow", command=lambda: self.follow_user(follower["name"]))
        follow_button.pack(pady=5)

        more_tweets_button = tk.Button(details_window, text="See More Tweets", command=lambda: self.more_tweets(follower["name"]))
        more_tweets_button.pack(pady=5)

    def follow_user(self, username):
        """Simulate following a user."""
        messagebox.showinfo("Follow", f"You are now following {username}!")

    def more_tweets(self, username):
        """Simulate viewing more tweets."""
        messagebox.showinfo("More Tweets", f"Displaying more tweets for {username}.")

if __name__ == "__main__":
    root = tk.Tk()
    root.title("List Followers")
    app = ListFollowersFrame("prj-sample.db", 2, master=root)  # Replace 1 with the actual user ID
    app.pack(fill="both", expand=True)
    root.geometry("510x400")
    root.mainloop()
