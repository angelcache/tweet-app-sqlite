import sqlite3

class Backend:
    def __init__(self, database_name):
        self.database_name = database_name
        self.conn = sqlite3.connect(database_name)
        self.cursor = self.conn.cursor()

    def get_users(self, search_term, page_number, page_size):
        """
        Fetches users from the database in ascending order by name.
        Returns a list of tuples.

        search_term: string
        """
        offset = (page_number - 1) * page_size
        # Fetch the first 5 users in ascending order by name
        self.cursor.execute(
        "SELECT usr, name, email, phone FROM users WHERE name LIKE '%' || ? || '%' ORDER BY LENGTH(name), name ASC LIMIT ? OFFSET ?", 
        (search_term, page_size, offset)
        )

        return list(map(self.format_user, self.cursor.fetchall()))
    
    def get_total_users(self, search_term):
        '''
            Fetches total number of users matching search term
            search_term: string
        '''
        self.cursor.execute("SELECT COUNT(*) FROM users WHERE name LIKE '%' || ? || '%'", (search_term,))
        return self.cursor.fetchone()[0]

    def format_user(self, user):
        """
            Formats a user tuple into a dictionary
            Returns a dictionary
            
            user: tuple
        """
        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "phone": user[3],
        }
    
    def format_user_as_string(self, user):
        """
            Formats a user dictionary into a string
            Returns a string

            user: dictionary
        """
        return f"{user['name']} | {user['email']} | {user['phone']}"
    

    def count_tweets_by_user(self, user_id):
        """
            Counts the number of tweets by a user
            Returns an integer
        """
        self.cursor.execute("SELECT COUNT(*) FROM tweets WHERE writer_id = ?", (user_id,))
        return self.cursor.fetchone()[0]

    def count_followers_by_user(self, user_id):
        """
            Counts the number of followers by a user
            Returns an integer
        """
        self.cursor.execute("SELECT COUNT(*) FROM follows WHERE flwee = ?", (user_id,))
        return self.cursor.fetchone()[0]

    def count_following_by_user(self, user_id):
        """
            Counts the number of following by a user
            Returns an integer
        """
        self.cursor.execute("SELECT COUNT(*) FROM follows WHERE flwer = ?", (user_id,))
        return self.cursor.fetchone()[0]


    def populate_user(self, user):
        """
            Populates the user dictionary with the following fields:
            - usr: user id
            - name: user name
            - email: user email
            - phone: user phone number
            
            + tweet_count: number of tweets
            + followers_count: number of followers
            + following_count: number of following
            
            Returns an expanded user dictionaryz
            
            user: dictionary
        """

        user["tweet_count"] = self.count_tweets_by_user(user["id"])
        user["followers_count"] = self.count_followers_by_user(user["id"])
        user["following_count"] = self.count_following_by_user(user["id"])

        return user
    

    def get_tweets_by_user(self, user_id, page_number, page_size):
        """
            Fetches tweets by a user
            Returns a dictionary
        """
        offset = (page_number - 1) * page_size
        self.cursor.execute("SELECT tid, writer_id, text, tdate, ttime, replyto_tid FROM tweets WHERE writer_id = ? ORDER BY tdate DESC, ttime DESC LIMIT ? OFFSET ?", (user_id, page_size, offset))
        return (map(self.format_tweet, self.cursor.fetchall()))
    
    def format_tweet(self, tweet):
        """
            Formats a tweet tuple into a dictionary
            Returns a dictionary
            
            tweet: tuple
        """
        return {
            "id": tweet[0],
            "writer_id": tweet[1],
            "text": tweet[2],
            "date": tweet[3],
            "time": tweet[4],
            "replyto_id": tweet[5],
        }

    def format_tweet_as_string(self, tweet):

        """
            Returns a string
        """

        return f"{tweet['id']} | {tweet['writer_id']} | {tweet['text']} | {tweet['date']} | {tweet['time']} | {tweet['replyto_id']}"
    

    def follow_user(self, follower_id, followee_id):
        """
        Allows a user to follow another user. Updates the start_date to the current date if the follow relationship already exists.
        Inserts a new row if it doesn't exist.
        """
        self.cursor.execute(
            """
            INSERT INTO follows (flwer, flwee, start_date)
            VALUES (?, ?, DATE('now'))
            ON CONFLICT(flwer, flwee) DO UPDATE SET start_date = DATE('now')
            """,
            (follower_id, followee_id)
        )
        self.conn.commit()

    def is_following(self, user_id, follower_id):
        """
            Checks if a user is following another user
            Returns a boolean
        """
        self.cursor.execute("SELECT COUNT(*) FROM follows WHERE flwee = ? AND flwer = ?", (follower_id, user_id))
        return self.cursor.fetchone()[0] > 0
