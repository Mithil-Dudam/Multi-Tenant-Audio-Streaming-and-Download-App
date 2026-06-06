from app.utils import get_metadata


class LRUCache:
    class Node:
        def __init__(self, song, metadata):
            self.song = song
            self.metadata = metadata
            self.next = None
            self.prev = None

    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = dict()
        self.head = self.Node(None, None)
        self.tail = self.Node(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head

    def cached_metadata(self, song):
        def mru_node(node):
            temp = self.head.next
            self.head.next = node
            node.prev = self.head
            temp.prev = node
            node.next = temp

        if song in self.cache:
            node = self.cache[song]
            node.prev.next = node.next
            node.next.prev = node.prev
            node.next = None
            node.prev = None
            mru_node(node)
            return node.metadata
        if self.capacity == 0:
            temp = self.tail.prev
            temp.prev.next = self.tail
            self.tail.prev = temp.prev
            temp.next = None
            temp.prev = None
            self.capacity += 1
            del self.cache[temp.song]
        metadata = get_metadata(song)
        node = self.Node(song, metadata)
        mru_node(node)
        self.cache[song] = node
        self.capacity -= 1
        return node.metadata
