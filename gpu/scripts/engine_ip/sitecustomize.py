"""Gives each engine of the KV-aware check an address of its own on one machine. Python loads this file by itself at the start.

LMCache reports its engine to the controller by IP address, and it finds that address by "connecting" a UDP socket to 8.8.8.8.
Two engines on one machine would report the same one. Here that single call answers ENGINE_IP; nothing else changes.
In Kubernetes every pod has its own address, so there this isn't needed."""
import os
import socket

mine = os.environ.get("ENGINE_IP")
if mine:
    connect = socket.socket.connect

    def connect_or_name_me(self, address):
        if self.type == socket.SOCK_DGRAM and address == ("8.8.8.8", 80):
            self.bind((mine, 0))
            address = (mine, 80)
        return connect(self, address)

    socket.socket.connect = connect_or_name_me
