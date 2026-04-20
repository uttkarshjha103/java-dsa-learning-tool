/**
 * Model class representing train status data.
 */
public class TrainStatus {
    private String trainNumber;
    private String trainName;
    private String currentStation;
    private String nextStation;
    private String status;
    private String delay;

    public TrainStatus(String trainNumber, String trainName,
                       String currentStation, String nextStation,
                       String status, String delay) {
        this.trainNumber = trainNumber;
        this.trainName = trainName;
        this.currentStation = currentStation;
        this.nextStation = nextStation;
        this.status = status;
        this.delay = delay;
    }

    public String getTrainNumber()    { return trainNumber; }
    public String getTrainName()      { return trainName; }
    public String getCurrentStation() { return currentStation; }
    public String getNextStation()    { return nextStation; }
    public String getStatus()         { return status; }
    public String getDelay()          { return delay; }
}
