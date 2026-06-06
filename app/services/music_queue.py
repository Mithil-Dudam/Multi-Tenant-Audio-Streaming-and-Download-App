from app.services.lru_cache import LRUCache

cache = LRUCache(10000)


class MusicQueue:
    class Node:
        def __init__(self, song, metadata):
            self.song = song
            self.metadata = metadata
            self.next = None
            self.prev = None

    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0
        self.songs = dict()
        self.current_song = None

    def add_song(self, song):
        if song in self.songs:
            self.remove_song(song)
            return self.add_song(song)
        metadata = cache.cached_metadata(song)
        node = self.Node(song, metadata)
        self.songs[song] = node
        self.size += 1
        if self.head is None:
            self.head = node
            self.tail = node
            self.head.next = self.tail
            self.head.prev = self.tail
            self.tail.prev = self.head
            self.tail.next = self.head
            self.current_song = node
            return {
                "message": "Song added to queue",
                "metadata": metadata,
                "song_path": song,
            }
        self.tail.next = node
        node.prev = self.tail
        node.next = self.head
        self.head.prev = node
        self.tail = node
        return {
            "message": "Song added to queue",
            "metadata": metadata,
            "song_path": song,
        }

    def remove_song(self, song):
        if self.size == 0:
            return "Queue is empty"
        if song not in self.songs:
            return "Song not in queue"
        node = self.songs[song]
        if self.size == 1:
            del self.songs[song]
            self.head = None
            self.tail = None
            self.size -= 1
            self.current_song = None
            return "Removed song from queue"
        if self.current_song == node:
            self.current_song = node.next
        node.next.prev = node.prev
        node.prev.next = node.next
        if node == self.head:
            self.head = node.next
        elif node == self.tail:
            self.tail = node.prev
        node.next = None
        node.prev = None
        self.size -= 1
        del self.songs[song]
        return "Removed song from queue"

    def play_song(self, song_path):
        if self.size == 0:
            return "Queue is empty"
        if song_path not in self.songs:
            return "Song not in queue"
        self.current_song = self.songs[song_path]
        return {
            "song_path": self.current_song.song,
            "metadata": self.current_song.metadata,
        }

    def play_next(self):
        if self.size == 0:
            return "Queue is empty"
        node = self.current_song
        self.current_song = node.next
        return {
            "song_path": self.current_song.song,
            "metadata": self.current_song.metadata,
        }

    def play_prev(self):
        if self.size == 0:
            return "Queue is empty"
        node = self.current_song
        self.current_song = node.prev
        return {
            "song_path": self.current_song.song,
            "metadata": self.current_song.metadata,
        }

    def view_queue(self):
        queue = []
        if self.size == 0:
            return queue
        node = self.head
        initial = node.song
        count = 0
        while node is not None:
            if count != 0 and node.song == initial:
                return queue
            queue.append({"song_path": node.song, "metadata": node.metadata})
            node = node.next
            count += 1
