<%@ page contentType="text/html;charset=UTF-8" %>
<%@ page import="TrainStatus" %>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>🚆 Train Status Result</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: 'Segoe UI', sans-serif;
  background: linear-gradient(135deg, #1a1a2e, #16213e, #0f3460);
  min-height: 100vh;
  display: flex; justify-content: center; align-items: center;
}
.card {
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.15);
  border-radius: 20px; padding: 40px;
  width: 100%; max-width: 480px;
  backdrop-filter: blur(10px);
}
h1 { color: #fff; font-size: 1.8em; margin-bottom: 24px; text-align: center; }
.row {
  display: flex; justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}
.row:last-child { border-bottom: none; }
.label { color: #aaa; font-size: 0.9em; }
.value { color: #fff; font-weight: bold; font-size: 0.95em; text-align: right; }
.on-time { color: #2ed573; }
.late { color: #ff4757; }
.back-btn {
  display: block; margin-top: 24px; text-align: center;
  padding: 12px; border-radius: 12px;
  background: rgba(255,255,255,0.1);
  color: #fff; text-decoration: none;
  border: 1px solid rgba(255,255,255,0.2);
  transition: background 0.2s;
}
.back-btn:hover { background: rgba(255,255,255,0.2); }
.not-found {
  text-align: center; color: #ff6b6b;
  font-size: 1.1em; padding: 20px 0;
}
.not-found span { display: block; color: #aaa; font-size: 0.85em; margin-top: 8px; }
</style>
</head>
<body>
<div class="card">
  <h1>🚆 Train Status</h1>
  <%
    TrainStatus ts = (TrainStatus) request.getAttribute("trainStatus");
    String trainNum = (String) request.getAttribute("trainNumber");
    if (ts != null) {
  %>
    <div class="row">
      <span class="label">Train Number</span>
      <span class="value"><%= ts.getTrainNumber() %></span>
    </div>
    <div class="row">
      <span class="label">Train Name</span>
      <span class="value"><%= ts.getTrainName() %></span>
    </div>
    <div class="row">
      <span class="label">Current Station</span>
      <span class="value">📍 <%= ts.getCurrentStation() %></span>
    </div>
    <div class="row">
      <span class="label">Next Station</span>
      <span class="value">➡️ <%= ts.getNextStation() %></span>
    </div>
    <div class="row">
      <span class="label">Status</span>
      <span class="value <%= ts.getStatus().equals("On Time") ? "on-time" : "late" %>">
        <%= ts.getStatus().equals("On Time") ? "✅" : "⚠️" %> <%= ts.getStatus() %>
      </span>
    </div>
    <div class="row">
      <span class="label">Delay</span>
      <span class="value"><%= ts.getDelay() %></span>
    </div>
  <% } else { %>
    <div class="not-found">
      ❌ Train not found
      <span>No data found for train number: <b><%= trainNum != null ? trainNum : "" %></b></span>
    </div>
  <% } %>
  <a href="index.html" class="back-btn">← Search Again</a>
</div>
</body>
</html>
