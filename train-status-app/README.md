# 🚆 Train Status Web Application

A Java Servlet-based web app to check train running status.

## Project Structure
```
train-status-app/
├── src/
│   ├── TrainStatus.java     # Model class
│   ├── TrainService.java    # Service layer (data/logic)
│   └── TrainServlet.java    # Controller (Servlet)
├── WebContent/
│   ├── index.html           # Search form
│   ├── result.jsp           # Result page
│   └── WEB-INF/
│       └── web.xml          # Servlet configuration
└── README.md
```

## How to Run (Apache Tomcat)

### Prerequisites
- JDK 11+
- Apache Tomcat 9+

### Steps
1. Copy `src/*.java` to your project's source folder
2. Add `servlet-api.jar` to classpath (from Tomcat's `lib/` folder)
3. Compile:
   ```
   javac -cp tomcat/lib/servlet-api.jar src/*.java -d WebContent/WEB-INF/classes
   ```
4. Deploy `WebContent/` as a WAR or directly to Tomcat's `webapps/` folder
5. Start Tomcat and open: `http://localhost:8080/TrainStatusApp/`

## Sample Train Numbers
| Number | Train Name |
|--------|-----------|
| 12002  | Shatabdi Express |
| 12301  | Howrah Rajdhani |
| 12951  | Mumbai Rajdhani |
| 12259  | Duronto Express |
| 22691  | Rajdhani Express |
| 12627  | Karnataka Express |
