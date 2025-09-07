import re
import sqlite3
import tkinter as tk
from tkinter import messagebox
from tkinter import simpledialog

class TweetFrame(tk.Frame):
    def __init__(self, current_database, current_user_id, master=None):
        super().__init__(master)
        self.master = master
        self.configure(bg="#edf2fb")

        self.current_page = 1  # will track the current page of tweets
        self.selected_tweet_id = None
        self.current_user_id = current_user_id # temporary until login / register has been implmented
        self.is_searching = False
        self.current_database = current_database

        # these are widgets used by some class methods
        self.tweet_listbox = None
        self.back_button = None
        self.next_button = None
        self.search_entry = None
        self.create_widgets()

    def create_widgets(self):
        tweet_label = tk.Label(self, text="Tweet Feed", font=("Arial", 16), fg="#03396c", bg="#edf2fb")
        tweet_label.pack(pady=10)

        # List box: instantiate list box
        listbox_frame = tk.Frame(self)
        listbox_frame.pack(pady=10)
        self.tweet_listbox = tk.Listbox(listbox_frame, selectmode="single", width=80, height=5)
        self.tweet_listbox.pack()

        # Feed Actions Frame
        feedActionsFrame = tk.LabelFrame(self, text="Change Feed", bg="#edf2fb", padx=10, pady=10)
        feedActionsFrame.pack(side="left", padx=5)

        # Compose Tweet Frame
        composeTweetFrame = tk.LabelFrame(self, text= "Compose a Tweet", bg="#edf2fb", padx=10, pady=10)
        composeTweetFrame.pack(side="left", padx=5)

        # Tweet Actions Frame
        tweetActionsFrame = tk.LabelFrame(self, text="Tweet Actions", bg="#edf2fb", padx=10, pady=10)
        tweetActionsFrame.pack(side="left", padx=5)

        # All the Feed Changes GUI - search keywords (labels, buttons, entry) and show following feed
        search_label = tk.Label(feedActionsFrame, text="Enter keywords (separate each with a comma):", bg="#edf2fb")
        search_label.pack()
        self.search_entry = tk.Entry(feedActionsFrame)
        self.search_entry.pack()
        search_button = tk.Button(feedActionsFrame, text="Search", command=self.search_button_click, bg="#b3dee2")
        search_button.pack()
        self.back_button = tk.Button(feedActionsFrame, text="Back", command=self.back_button_click, bg="#daeaf6", state=tk.DISABLED)
        self.back_button.pack(side=tk.LEFT, padx=5)
        self.next_button = tk.Button(feedActionsFrame, text="Next", command=self.next_button_click, bg="#daeaf6", state=tk.DISABLED)  # allows user to see next 5 searched tweets
        self.next_button.pack(side=tk.LEFT, padx=5) 
        show_all_button = tk.Button(feedActionsFrame, text="Show Following Feed", bg="#c1d3fe", command=self.show_following_feed)
        show_all_button.pack(pady=5)

        # All the Composing Tweet GUI - new tweet or reply to a tweet
        add_button = tk.Button(composeTweetFrame, text="Add New Tweet", bg="#ddedea", command=self.dialog_new_tweet)
        add_button.pack(pady=5)
        reply_button = tk.Button(composeTweetFrame, text="Reply to Tweet", bg="#fce1e4", command=self.dialog_reply_tweet)
        reply_button.pack(pady=5)

        # All the Tweet Actions GUI - viewing details and retweet
        retweet_button = tk.Button(tweetActionsFrame, text="Retweet", bg="#fcf4dd", command=self.retweet_tweet)
        retweet_button.pack(pady=5)
        view_button = tk.Button(tweetActionsFrame, text="View Details", bg="#e8dff5", command=self.view_tweet_details)
        view_button.pack(pady=5)

        self.show_following_feed() # shows following feed when frame first runs

    # Displays the results on the list box of either show following feed button or search button
    def display_results(self, results, has_more_pages):
        self.tweet_listbox.delete(0, tk.END) 

        for result in results:  # Insert the new results
            tweet_summary = f"{result[0]} | User {result[1]} | {result[2]} | {result[3]} | {result[4]}"
            self.tweet_listbox.insert(tk.END, tweet_summary)

        # Enable or disable the buttons based on whether there is more pages of tweets or not
        if self.current_page == 1:
            self.back_button.config(state=tk.DISABLED)
        else:
            self.back_button.config(state=tk.NORMAL)

        if not has_more_pages:
            self.next_button.config(state=tk.DISABLED)
        else:
            self.next_button.config(state=tk.NORMAL)

    # Shows the tweets or retweets of people who current user follows
    def show_following_feed(self, page=1):
        self.is_searching = False

        conn = sqlite3.connect(self.current_database)
        cursor = conn.cursor()

        # Query selects all tweets from users the current user is following
        query = """
            SELECT DISTINCT t.tid, t.writer_id, t.text, t.tdate, t.ttime
            FROM tweets t
            LEFT JOIN retweets r ON t.tid = r.tid
            WHERE (t.writer_id IN (
                SELECT flwee FROM follows WHERE flwer = ?
            ) OR r.retweeter_id IN (
                SELECT flwee FROM follows WHERE flwer = ?
            )) AND t.writer_id != ?
            ORDER BY t.tdate DESC, t.ttime DESC
            LIMIT 5 OFFSET ?
        """

        cursor.execute(query, (self.current_user_id, self.current_user_id, self.current_user_id, 5 * (page - 1)))
        results = cursor.fetchall()
        
        # This query checks out the total amount of tweets + retweets from users 
        cursor.execute("""
            SELECT COUNT(*) 
            FROM tweets t
            LEFT JOIN retweets r ON t.tid = r.tid
            WHERE t.writer_id IN (
                SELECT flwee FROM follows WHERE flwer = ?
            ) OR r.retweeter_id IN (
                SELECT flwee FROM follows WHERE flwer = ?  
            )
        """, (self.current_user_id, self.current_user_id))
        total_results = cursor.fetchone()[0]
        conn.close()
        
        has_more_pages = total_results > 5 * page # Check if there are more pages
        self.display_results(results, has_more_pages)

        return results, has_more_pages

    # search for any tweet that matches keyword
    def search_tweets(self, keywords, page=1):
        conn = sqlite3.connect(self.current_database)
        cursor = conn.cursor()

        # Deals with multiple keywords, if its # will compare to a hashtag, without hashtag it compares it to the tweet text
        where_conditions = []
        keyword_queries = []

        for keyword in keywords:
            if keyword.startswith('#'):
                where_conditions.append("LOWER(hm.term) = ?") # = for exact matches of hashtags
                keyword_queries.append(f"{keyword}")
            else:
                # Deals with full word matching
                where_conditions.append(
                    "(LOWER(t.text) LIKE ? OR LOWER(t.text) LIKE ? OR LOWER(t.text) LIKE ? OR LOWER(t.text) = ?)"
                )
                keyword_queries.append(f"{keyword.lower()} %") # Includes word at the start of the text
                keyword_queries.append(f"% {keyword.lower()} %") # word sorrounded by spaces
                keyword_queries.append(f"% {keyword.lower()}") # word at the end of the text
                keyword_queries.append(f"{keyword.lower()}") # Exact matching for entire text

                # Matching it with the hashtag as well
                where_conditions.append("LOWER(hm.term) = ?")
                keyword_queries.append(f"#{keyword}")

        where_clause = " OR ".join(where_conditions) # or, so only need to satisfy atleast one keyword

        # Construct the main query: joins tweets and hashtags
        query = f"""
            SELECT DISTINCT t.tid, t.writer_id, t.text, t.tdate, t.ttime 
            FROM tweets t
            LEFT JOIN hashtag_mentions hm ON t.tid = hm.tid
            WHERE {where_clause}
            ORDER BY t.tdate DESC, t.ttime DESC
            LIMIT 5 OFFSET ?
        """
        keyword_queries.append(5 * (page-1)) # add offset parameter

        cursor.execute(query, keyword_queries) # keyword_queries used to replace the ? in the query
        results = cursor.fetchall()

        # Query to count the total number of results for pagination
        cursor.execute(f"""
            SELECT COUNT(DISTINCT t.tid)
            FROM tweets t
            LEFT JOIN hashtag_mentions hm ON t.tid = hm.tid
            WHERE {where_clause}
        """, keyword_queries[:-1]) # keyword queries not including the offset
        
        total_results = cursor.fetchone()[0]
        
        conn.close()

        has_more_pages = total_results > 5 * page # Check if there are more pages
        return results, has_more_pages

    # When search button is clicked, sends keywords list to search tweet method
    def search_button_click(self):
        keywords = [word.strip().lower() for word in self.search_entry.get().split(",") if word.strip()]
        
        # Ensure there's at least one keyword entered
        if not keywords or not any(keywords):
            messagebox.showinfo("No keywords entered", "Please enter some keywords to search.")
            return

        self.current_page = 1
        self.is_searching = True
        results, has_more_pages = self.search_tweets(keywords, page=self.current_page)
        if not results:
            messagebox.showinfo("No Results", "No tweets found for the given keywords.")
        self.display_results(results, has_more_pages)

    # when back button is clicked, it will move current 'page' back by 1 if current page greater than 1
    def back_button_click(self):
        if self.current_page > 1:
            if self.is_searching:
                keywords = [word.strip().lower() for word in self.search_entry.get().split(",") if word.strip()]
                results, has_more_pages = self.search_tweets(keywords, page=self.current_page - 1)
            else: 
                results, has_more_pages = self.show_following_feed(page=self.current_page - 1)

            # Deals with situation where the user changes keyword and clicks on next button instead of search
            if not results:
                messagebox.showinfo("End of Results", "Note: do not change keyword without clicking search!")
            else:
                self.current_page -=1
                self.display_results(results, has_more_pages)

    # when next button is clicked, it will move current 'page' forward by 1
    def next_button_click(self):
        if self.is_searching:
            keywords = [word.strip().lower() for word in self.search_entry.get().split(",") if word.strip()]
            results, has_more_pages = self.search_tweets(keywords, page=self.current_page + 1)
        else:
            results, has_more_pages = self.show_following_feed(page=self.current_page + 1)

        if not results:
            messagebox.showinfo("End of Results", "Note: do not change keyword without clicking search!")
        else:
            self.current_page += 1
            self.display_results(results, has_more_pages)

    # showing the amount of retweets and replies of the selected tweet
    def view_tweet_details(self):
        selected_index = self.tweet_listbox.curselection() # gets the selected tweet
        if not selected_index:
            messagebox.showinfo("Selection Error", "Please select a tweet first.")
            return

        selected_tweet = self.tweet_listbox.get(selected_index)
        self.selected_tweet_id = selected_tweet.split(" | ")[0] # gets rid of the " | " dividers and retrieves id

        conn = sqlite3.connect(self.current_database)
        cursor = conn.cursor()

        # This query finds the amount of retweets and replies to show as details
        cursor.execute("""
            SELECT COUNT(r.tid), COUNT(reply.tid)
            FROM tweets t
            LEFT JOIN retweets r ON t.tid = r.tid
            LEFT JOIN tweets reply ON t.tid = reply.replyto_tid
            WHERE t.tid = ?
        """, (self.selected_tweet_id,))
        retweets, replies = cursor.fetchone()
        conn.close()

        stats_message = f"Tweet ID: {self.selected_tweet_id}\nRetweets: {retweets}\nReplies: {replies}"
        messagebox.showinfo("Tweet Statistics", stats_message)

    # Inserts new tweet into tweets table 
    def add_new_tweet(self, tweet_text, reply_to_tid=None, hashtags=None):
        conn = sqlite3.connect(self.current_database)
        cursor = conn.cursor()

        # get current max tid and add 1 for this new tweet
        cursor.execute("SELECT MAX(tid) FROM tweets;")
        max_tid = cursor.fetchone()[0]
        new_tid = max_tid + 1 if max_tid is not None else 1

        # Insert the new tweet, uses SQLite's CURRENT_DATE and CURRENT_TIME
        cursor.execute("""
            INSERT INTO tweets (tid, writer_id, text, tdate, ttime, replyto_tid)
            VALUES (?, ?, ?, CURRENT_DATE, CURRENT_TIME, ?)
        """, (new_tid, self.current_user_id, tweet_text, reply_to_tid))

        # If there are hashtags, insert them into the 'hashtag_mentions' table
        if hashtags:
            for hashtag in hashtags:
                cursor.execute("""
                    INSERT INTO hashtag_mentions (tid, term)
                    VALUES (?, ?)
                """, (new_tid, hashtag))

        conn.commit()
        conn.close()
        print(f"Tweet with ID {new_tid} added successfully.")

    # Dialog for adding a new tweet, uses regex to get the hashtags
    def dialog_new_tweet(self):
        tweet_text = simpledialog.askstring("New Tweet", "Enter your tweet text:")
        if tweet_text:
            hashtags = [tag for tag in re.findall(r'#\w+', tweet_text)] # extract hashtags from tweet

            normalized_hashtags = [tag.lower() for tag in hashtags] # for checking duplicates, case insensitive

            # Check if tweet contains standalone '#'
            if "#" in tweet_text.split():
                messagebox.showinfo("Error", "Not a valid tweet. Standalone '#' is not a valid hashtag.")
                return
            
            # Check if there are duplicate hashtags
            if len(normalized_hashtags) != len(set(normalized_hashtags)): # there are duplicates
                messagebox.showinfo("Error", "There cannot be duplicate hashtags.")
                return
            
            # If no duplicates, we store the orginal case of hashtags
            self.add_new_tweet(tweet_text, None, hashtags)
            messagebox.showinfo("Success", "Tweet added successfully!")
        else:
            messagebox.showinfo("No Text", "No new Tweet added.")

    # Dialog for replying to a tweet, uses regex to get the hashtags
    def dialog_reply_tweet(self):

        selected_index = self.tweet_listbox.curselection()
        if not selected_index:
            messagebox.showinfo("Nothing Selected", "Please select a tweet first.")
            return

        tweet_text = simpledialog.askstring("Reply to Tweet", "Enter your reply text:")
        if tweet_text:
            hashtags = [tag for tag in re.findall(r'#\w+', tweet_text)]
            normalized_hashtags = [tag.lower() for tag in hashtags] # for checking duplicates, case insensitive

            # Check if tweet contains standalone '#'
            if "#" in tweet_text.split():
                messagebox.showinfo("Error", "Not a valid tweet. Standalone '#' is not a valid hashtag.")
                return
            
            # Check if there are duplicate hashtags
            if len(normalized_hashtags) != len(set(normalized_hashtags)): # there are duplicates
                messagebox.showinfo("Error", "There cannot be duplicate hashtags.")
                return
            
            self.add_new_tweet(tweet_text, self.selected_tweet_id, hashtags)
            messagebox.showinfo("Success", "Tweet added successfully!")

    def retweet_tweet(self):
        selected_index = self.tweet_listbox.curselection()
        if not selected_index:
            messagebox.showinfo("Selection Error", "Please select a tweet first.")
            return
        selected_tweet = self.tweet_listbox.get(selected_index)
        self.selected_tweet_id = selected_tweet.split(" | ")[0]

        conn = sqlite3.connect(self.current_database)
        cursor = conn.cursor()
        
        # This query gets the writer_id of original tweet
        cursor.execute("""
                    SELECT writer_id
                    FROM tweets
                    WHERE tid = ?
                    """, (self.selected_tweet_id,))
        writer_id = cursor.fetchone()

        # If user is trying to retweet their own tweet, messagebox will appear
        if writer_id[0] == self.current_user_id:
            messagebox.showinfo("Retweet Error", "You cannot retweet your own tweet.")
            conn.close()
            return
        
        # Query that checks if they have retweeted the tweet
        cursor.execute("""
                    SELECT COUNT(*) FROM retweets
                    WHERE tid = ? AND retweeter_id = ?
                    """, (self.selected_tweet_id, self.current_user_id))
        already_retweeted = cursor.fetchone()[0]

        if already_retweeted > 0:
            messagebox.showinfo("Retweet Error", "You have already retweeted this tweet")
            conn.close()
            return

        if writer_id:
            writer_id = writer_id[0]
            spam_flag = 0 # automatically considers it as not a spam
            # This query inserts a new retweet into retweets table
            cursor.execute("""
                INSERT INTO retweets (tid, retweeter_id, writer_id, spam, rdate)
                VALUES (?, ?, ?, ?, CURRENT_DATE)
            """,(self.selected_tweet_id, self.current_user_id, writer_id, spam_flag)) # current user is the retweeter
            
            conn.commit()
            conn.close()

            stats_message = f"Tweet {self.selected_tweet_id} succesfully retweeted"
            messagebox.showinfo("Retweeted", stats_message)
        else: 
            conn.close()
            messagebox.showinfo("Error", "Unable to find tweet writers information.")

# To test the frame
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Tweet App")
    app = TweetFrame("prj-sample.db", 2, master=root)  
    app.pack(fill="both", expand=True)
    root.mainloop()