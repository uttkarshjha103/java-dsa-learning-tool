import java.io.IOException;
import javax.servlet.ServletException;
import javax.servlet.annotation.WebServlet;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

/**
 * Controller servlet — handles train status requests.
 * URL: /status
 */
@WebServlet("/status")
public class TrainServlet extends HttpServlet {

    private TrainService trainService;

    @Override
    public void init() {
        trainService = new TrainService();
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String trainNumber = req.getParameter("trainNumber");
        TrainStatus status = null;

        if (trainNumber != null && !trainNumber.trim().isEmpty()) {
            status = trainService.getStatus(trainNumber.trim());
        }

        req.setAttribute("trainStatus", status);
        req.setAttribute("trainNumber", trainNumber);
        req.getRequestDispatcher("/result.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        doGet(req, resp);
    }
}
