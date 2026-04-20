# Requirements Document

## Introduction

A real-time console-based chat application built in C++ using Winsock2 for Windows networking. Multiple clients connect to a central server which broadcasts messages to all connected clients. The system demonstrates core DSA concepts including a message queue (FIFO processing), hash map (user management), and a custom linked list (chat history storage). Chat history is persisted to a file.

## Glossary

- **Server**: The central C++ process that accepts client connections, manages users, broadcasts messages, and stores chat history
- **Client**: A C++ console process that connects to the Server, sends messages, and displays received messages
- **Message_Queue**: A FIFO queue (`std::queue<std::string>`) used by the Server to buffer and process incoming messages in order
- **User_Map**: A hash map (`std::map<int, std::string>`) mapping socket descriptors to usernames
- **Chat_History**: A custom singly linked list that stores all messages exchanged during a session
- **Broadcaster**: The Server component responsible for sending a message to all connected clients
- **Socket**: A Winsock2 SOCKET handle representing a network connection endpoint
- **Chat_History_File**: The file `chat_history.txt` where the Server persists all messages

---

## Requirements

### Requirement 1: Server Initialization and Connection Acceptance

**User Story:** As a developer, I want the server to start up and accept multiple client connections, so that clients can join the chat session.

#### Acceptance Criteria

1. WHEN the Server starts, THE Server SHALL initialize Winsock2, bind to a configurable port (default 8080), and begin listening for incoming connections
2. WHEN a client attempts to connect, THE Server SHALL accept the connection and assign it a unique Socket handle
3. WHEN a client connects, THE Server SHALL spawn a dedicated `std::thread` to handle that client's communication
4. WHEN a client connects, THE Server SHALL prompt the client to enter a username and store the mapping in the User_Map
5. IF Winsock2 initialization fails, THEN THE Server SHALL display a descriptive error message and exit with a non-zero status code
6. IF binding to the specified port fails, THEN THE Server SHALL display a descriptive error message and exit with a non-zero status code

---

### Requirement 2: User Management via Hash Map

**User Story:** As a developer, I want the server to track connected users using a hash map, so that messages can be attributed to the correct username.

#### Acceptance Criteria

1. THE User_Map SHALL store a mapping from each client's Socket descriptor (integer key) to the client's username (string value)
2. WHEN a new client provides a username, THE Server SHALL insert the socket-to-username entry into the User_Map
3. WHEN a client disconnects, THE Server SHALL remove the client's entry from the User_Map
4. WHEN the Server broadcasts a message, THE Server SHALL look up the sender's username from the User_Map to format the message as `[Username]: Message`
5. IF a client provides an empty username, THEN THE Server SHALL assign the default username `"Anonymous"`

---

### Requirement 3: Message Queue for FIFO Processing

**User Story:** As a developer, I want incoming messages to be processed in FIFO order using a queue, so that message ordering is preserved.

#### Acceptance Criteria

1. THE Message_Queue SHALL be implemented using `std::queue<std::string>` and shared across all client handler threads
2. WHEN a client handler thread receives a message, THE Server SHALL enqueue the formatted message (`[Username]: Message`) into the Message_Queue
3. WHEN the Message_Queue is non-empty, THE Broadcaster SHALL dequeue messages one at a time and broadcast each to all connected clients
4. WHILE the Server is running, THE Broadcaster SHALL continuously process the Message_Queue in a dedicated thread
5. WHEN multiple threads access the Message_Queue concurrently, THE Server SHALL protect the Message_Queue with a `std::mutex` to prevent data races

---

### Requirement 4: Chat History via Custom Linked List

**User Story:** As a developer, I want all messages stored in a custom linked list, so that the chat history can be retrieved and persisted.

#### Acceptance Criteria

1. THE Chat_History SHALL be implemented as a custom singly linked list with nodes containing a `std::string` message field and a pointer to the next node
2. WHEN a message is broadcast, THE Server SHALL append the formatted message to the tail of the Chat_History linked list
3. WHEN the Server shuts down gracefully, THE Server SHALL write all nodes of the Chat_History linked list to the Chat_History_File in order from head to tail
4. WHEN the Server starts, THE Server SHALL load existing messages from the Chat_History_File into the Chat_History linked list if the file exists
5. IF the Chat_History_File cannot be opened for writing, THEN THE Server SHALL display a warning message and continue operation without persisting history

---

### Requirement 5: Message Broadcasting

**User Story:** As a user, I want messages I send to appear on all connected clients' screens, so that everyone in the chat can see them.

#### Acceptance Criteria

1. WHEN the Broadcaster dequeues a message, THE Server SHALL send the message to every Socket in the User_Map
2. WHEN broadcasting, THE Server SHALL skip the sender's own Socket to avoid echo (optional, configurable)
3. WHEN a client's Socket send fails during broadcast, THE Server SHALL remove that client from the User_Map and close the Socket
4. THE Server SHALL format all broadcast messages as `[Username]: Message\n`

---

### Requirement 6: Client Connection and Communication

**User Story:** As a user, I want to connect to the server, enter my username, and send/receive messages in real time, so that I can participate in the chat.

#### Acceptance Criteria

1. WHEN the Client starts, THE Client SHALL connect to the Server using a configurable IP address and port (default `127.0.0.1:8080`) via Winsock2
2. WHEN the Client connects successfully, THE Client SHALL prompt the user to enter a username and send it to the Server
3. WHEN the Client is connected, THE Client SHALL spawn a dedicated `std::thread` to continuously receive and display incoming messages
4. WHEN the user types a message and presses Enter, THE Client SHALL send the message to the Server
5. WHEN the Client receives a message from the Server, THE Client SHALL display it immediately in the console
6. IF the Server connection is refused or fails, THEN THE Client SHALL display a descriptive error message and exit with a non-zero status code
7. WHEN the user types `/quit`, THE Client SHALL disconnect from the Server and exit cleanly

---

### Requirement 7: Multi-threading Safety

**User Story:** As a developer, I want all shared data structures to be thread-safe, so that concurrent client operations do not cause data corruption.

#### Acceptance Criteria

1. THE Server SHALL protect the User_Map with a `std::mutex` whenever it is read or modified from multiple threads
2. THE Server SHALL protect the Message_Queue with a `std::mutex` whenever it is read or modified from multiple threads
3. THE Server SHALL protect the Chat_History linked list with a `std::mutex` whenever it is appended to from multiple threads
4. WHEN a thread acquires a mutex, THE Server SHALL release the mutex in all code paths including error paths (use `std::lock_guard`)

---

### Requirement 8: Graceful Shutdown and Cleanup

**User Story:** As a developer, I want the server and client to shut down cleanly, so that resources are released and history is saved.

#### Acceptance Criteria

1. WHEN the Server receives a shutdown signal (e.g., Ctrl+C or `/shutdown` command), THE Server SHALL stop accepting new connections
2. WHEN the Server shuts down, THE Server SHALL write the Chat_History linked list to the Chat_History_File before exiting
3. WHEN the Server shuts down, THE Server SHALL call `closesocket()` on all open Sockets and `WSACleanup()`
4. WHEN the Client disconnects, THE Client SHALL call `closesocket()` on its Socket and `WSACleanup()`
5. IF a client disconnects unexpectedly, THEN THE Server SHALL detect the closed Socket, remove the user from the User_Map, and log a disconnect message to the console

---

### Requirement 9: Build and Compilation

**User Story:** As a developer, I want the project to compile cleanly on Windows with g++ or MSVC, so that it is easy to build and run.

#### Acceptance Criteria

1. THE Server and Client SHALL compile with `g++ -o server server.cpp chat_history.cpp -lws2_32 -std=c++17 -pthread` on Windows with MinGW
2. THE Server and Client SHALL compile with MSVC using `/std:c++17` and linking against `ws2_32.lib`
3. THE project SHALL include a `README.md` with build instructions for both g++ and MSVC
4. THE source files SHALL include all required headers: `<winsock2.h>`, `<ws2tcpip.h>`, `<thread>`, `<mutex>`, `<queue>`, `<map>`, `<string>`, `<fstream>`
