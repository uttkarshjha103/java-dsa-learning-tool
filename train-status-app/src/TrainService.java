import java.util.HashMap;
import java.util.Map;

/**
 * Service layer — provides train status data.
 * Uses a dummy dataset simulating real Indian trains.
 */
public class TrainService {

    // Dummy train database: trainNumber -> TrainStatus
    private static final Map<String, TrainStatus> TRAINS = new HashMap<>();

    static {
        TRAINS.put("12002", new TrainStatus("12002", "Shatabdi Express",
                "New Delhi", "Kanpur Central", "Running Late", "15 min"));
        TRAINS.put("12301", new TrainStatus("12301", "Howrah Rajdhani",
                "Mughal Sarai", "Patna Junction", "On Time", "0 min"));
        TRAINS.put("12951", new TrainStatus("12951", "Mumbai Rajdhani",
                "Vadodara Junction", "Surat", "On Time", "0 min"));
        TRAINS.put("12259", new TrainStatus("12259", "Duronto Express",
                "Nagpur", "Bhopal Junction", "Running Late", "30 min"));
        TRAINS.put("22691", new TrainStatus("22691", "Rajdhani Express",
                "Bangalore City", "Jolarpettai", "On Time", "0 min"));
        TRAINS.put("12627", new TrainStatus("12627", "Karnataka Express",
                "Pune Junction", "Daund Junction", "Running Late", "10 min"));
        TRAINS.put("11001", new TrainStatus("11001", "Deccan Express",
                "Lonavala", "Pune Junction", "On Time", "0 min"));
        TRAINS.put("12004", new TrainStatus("12004", "New Delhi Shatabdi",
                "Amritsar Junction", "Jalandhar City", "On Time", "0 min"));
    }

    /**
     * Fetch train status by train number.
     * Returns null if train not found.
     */
    public TrainStatus getStatus(String trainNumber) {
        if (trainNumber == null || trainNumber.trim().isEmpty()) return null;
        return TRAINS.get(trainNumber.trim());
    }
}
