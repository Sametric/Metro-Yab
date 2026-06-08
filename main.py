from flask import Flask, render_template, request
import heapq
import pyodbc

app = Flask(__name__)

STATION_TIME = 2.5
LINE_CHANGE_TIME = 6

connection = pyodbc.connect(
    "Driver={ODBC Driver 17 for SQL Server};"
    "Server=localhost;"
    "Database=Metro;"
    "Trusted_Connection=yes;"
)

cursor = connection.cursor()


def load_graph():
    graph = {}
    query = "SELECT FromStationID, ToStationID, LineName FROM Connections"
    cursor.execute(query)
    rows = cursor.fetchall()

    for row in rows:
        a = row.FromStationID
        b = row.ToStationID

        if a not in graph:
            graph[a] = {}
        if b not in graph:
            graph[b] = {}

        graph[a][b] = {"line": row.LineName}
        graph[b][a] = {"line": row.LineName}

    return graph


metro_graph = load_graph()

def load_station_names():
    query = "SELECT StationID, StationName FROM Stations"
    cursor.execute(query)
    rows = cursor.fetchall()

    stations = {}
    for row in rows:
        stations[row.StationID] = row.StationName

    return stations


station_names = load_station_names()


def dijkstra(graph, start, end):
    queue = [(0, start, [start], None, 0)]
    visited = set()

    while queue:
        time, station, path, current_line, changes = heapq.heappop(queue)

        if station in visited:
            continue

        visited.add(station)

        if station == end:
            return {"path": path, "time": time, "changes": changes}

        for neighbor, info in graph.get(station, {}).items():
            new_line = info["line"]
            new_time = time + STATION_TIME
            new_changes = changes

            if current_line is not None and new_line != current_line:
                new_changes += 1
                new_time += LINE_CHANGE_TIME

            heapq.heappush(queue, (new_time, neighbor, path + [neighbor], new_line, new_changes))

    return None


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    cursor.execute("SELECT StationID, StationName FROM Stations ORDER BY StationName")
    stations = cursor.fetchall()

    if request.method == "POST":
        start = int(request.form["start_station"])
        end = int(request.form["end_station"])
        result = dijkstra(metro_graph, start, end)

        if result:
            result["stations_count"] = len(result["path"]) - 1
            result["total_time"] = result["time"]
            result["path_names"] = [station_names[s] for s in result["path"]]

        if result is None:
            error = "No route found"

    return render_template("index.html", stations=stations, result=result, error=error)


if __name__ == "__main__":
    app.run(debug=True)