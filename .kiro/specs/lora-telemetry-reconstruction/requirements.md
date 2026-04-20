# Requirements Document

## Introduction

This document specifies requirements for a predictive reconstruction middleware that processes fragmented LoRa telemetry data for an intelligence dashboard. The system addresses packet loss and data fragmentation inherent in LoRa networks by implementing intelligent reconstruction, state estimation, and visual differentiation between verified and estimated tracking data.

## Glossary

- **Reconstruction_Middleware**: The data-processing component that receives, validates, reconstructs, and outputs telemetry data
- **LoRa_Gateway**: The network device that transmits low-bitrate, high-latency telemetry streams
- **Historical_Data_Buffer**: A storage component containing previous telemetry packets with timestamps, coordinates, velocity, and heading
- **Kalman_Filter**: A state estimation algorithm that predicts current position based on previous states and measurements
- **Dashboard**: The intelligence visualization system that renders tracking data
- **Verified_Data**: Telemetry data that passed integrity validation with complete syntax and valid checksums
- **Estimated_Data**: Telemetry data reconstructed through predictive algorithms when original data is fragmented
- **Fragmented_Packet**: A telemetry packet with incomplete JSON strings, malformed NMEA sentences, or failed checksums
- **Complete_Packet**: A telemetry packet with valid syntax, complete structure, and passing checksums
- **NMEA_Sentence**: A standard format for GPS data transmission (e.g., $GPGGA, $GPRMC)
- **JSON_Telemetry**: Telemetry data encoded in JavaScript Object Notation format
- **Coordinate**: A geographic position represented as latitude and longitude in decimal degrees
- **Velocity**: Speed and direction of movement measured in meters per second
- **Heading**: Direction of travel measured in degrees from true north (0-360)

## Requirements

### Requirement 1: Detect Packet Fragmentation

**User Story:** As an intelligence analyst, I want the system to automatically detect fragmented telemetry packets, so that I can identify which data requires reconstruction.

#### Acceptance Criteria

1. WHEN a telemetry packet is received from the LoRa_Gateway, THE Reconstruction_Middleware SHALL validate JSON syntax completeness
2. WHEN a telemetry packet is received from the LoRa_Gateway, THE Reconstruction_Middleware SHALL validate NMEA_Sentence structure against standard format patterns
3. WHEN a telemetry packet contains a checksum field, THE Reconstruction_Middleware SHALL verify the checksum matches the payload
4. IF checksum verification fails, THEN THE Reconstruction_Middleware SHALL classify the packet as a Fragmented_Packet
5. IF JSON syntax is incomplete, THEN THE Reconstruction_Middleware SHALL classify the packet as a Fragmented_Packet
6. IF NMEA_Sentence structure is malformed, THEN THE Reconstruction_Middleware SHALL classify the packet as a Fragmented_Packet
7. WHEN a packet passes all validation checks, THE Reconstruction_Middleware SHALL classify the packet as a Complete_Packet

### Requirement 2: Store Historical Telemetry Data

**User Story:** As a system operator, I want the middleware to maintain a buffer of previous telemetry data, so that predictive algorithms can analyze movement patterns.

#### Acceptance Criteria

1. WHEN a Complete_Packet is validated, THE Reconstruction_Middleware SHALL store the packet in the Historical_Data_Buffer with timestamp
2. THE Historical_Data_Buffer SHALL retain telemetry data for at least the two most recent Complete_Packets per tracked entity
3. WHEN storing telemetry data, THE Reconstruction_Middleware SHALL extract and store Coordinate, Velocity, and Heading values
4. WHEN the Historical_Data_Buffer exceeds storage capacity, THE Reconstruction_Middleware SHALL remove the oldest telemetry data per tracked entity
5. THE Reconstruction_Middleware SHALL maintain separate Historical_Data_Buffer entries for each unique tracked entity identifier

### Requirement 3: Predict Position Using State Estimation

**User Story:** As an intelligence analyst, I want the system to estimate current position when packets are fragmented, so that tracking continuity is maintained during data loss.

#### Acceptance Criteria

1. WHEN a Fragmented_Packet is detected AND the Historical_Data_Buffer contains at least two previous Complete_Packets for the entity, THE Reconstruction_Middleware SHALL apply the Kalman_Filter to estimate current Coordinate
2. WHEN applying the Kalman_Filter, THE Reconstruction_Middleware SHALL use the two most recent Coordinate values, Velocity, and Heading from the Historical_Data_Buffer
3. WHEN applying the Kalman_Filter, THE Reconstruction_Middleware SHALL incorporate time elapsed since the last Complete_Packet
4. WHEN a Fragmented_Packet contains partial Coordinate data, THE Reconstruction_Middleware SHALL use the partial data as a measurement input to the Kalman_Filter
5. WHEN the Historical_Data_Buffer contains fewer than two Complete_Packets for an entity, THE Reconstruction_Middleware SHALL output the Fragmented_Packet with a status indicator showing insufficient data for estimation

### Requirement 4: Reconstruct Incomplete Data Structures

**User Story:** As a system operator, I want the middleware to automatically repair incomplete JSON and NMEA structures, so that downstream systems can parse the telemetry data.

#### Acceptance Criteria

1. WHEN a JSON_Telemetry packet is missing closing braces or brackets, THE Reconstruction_Middleware SHALL append the required closing characters
2. WHEN a JSON_Telemetry packet is missing opening braces or brackets, THE Reconstruction_Middleware SHALL prepend the required opening characters
3. WHEN an NMEA_Sentence is missing the leading dollar sign, THE Reconstruction_Middleware SHALL prepend the dollar sign character
4. WHEN an NMEA_Sentence is missing the trailing checksum, THE Reconstruction_Middleware SHALL calculate and append the correct checksum
5. WHEN reconstructing data structures, THE Reconstruction_Middleware SHALL use Estimated_Data values from the Kalman_Filter for missing coordinate fields
6. WHEN reconstruction is successful, THE Reconstruction_Middleware SHALL mark the output packet as Estimated_Data

### Requirement 5: Output Verified and Estimated Data with Status Indicators

**User Story:** As an intelligence analyst, I want to distinguish between verified and estimated tracking data, so that I can assess data reliability during analysis.

#### Acceptance Criteria

1. WHEN outputting a Complete_Packet, THE Reconstruction_Middleware SHALL include a status field with value "verified"
2. WHEN outputting a reconstructed packet, THE Reconstruction_Middleware SHALL include a status field with value "estimated"
3. WHEN outputting any packet, THE Reconstruction_Middleware SHALL include a timestamp field with the packet reception time in ISO 8601 format
4. WHEN outputting an Estimated_Data packet, THE Reconstruction_Middleware SHALL include a confidence score between 0.0 and 1.0 based on Kalman_Filter covariance
5. THE Reconstruction_Middleware SHALL output packets in the same format as received (JSON_Telemetry or NMEA_Sentence) with added status metadata

### Requirement 6: Render Visual Distinction on Dashboard

**User Story:** As an intelligence analyst, I want estimated positions to appear visually distinct from verified positions on the map, so that I can quickly identify data quality during operations.

#### Acceptance Criteria

1. WHEN the Dashboard receives a packet with status "verified", THE Dashboard SHALL render the position with a solid dot marker
2. WHEN the Dashboard receives a packet with status "estimated", THE Dashboard SHALL render the position with a hollow dot marker
3. WHEN the Dashboard receives a packet with status "estimated", THE Dashboard SHALL render the position with a distinct color from verified positions
4. WHEN the Dashboard receives a subsequent Complete_Packet for an entity after Estimated_Data, THE Dashboard SHALL update the display to show the verified position
5. THE Dashboard SHALL maintain visual continuity by connecting estimated and verified positions with a track line

### Requirement 7: Handle LoRa Network Characteristics

**User Story:** As a system operator, I want the middleware to handle low-bitrate and high-latency LoRa streams, so that the system performs reliably under network constraints.

#### Acceptance Criteria

1. THE Reconstruction_Middleware SHALL process telemetry packets with arrival delays up to 30 seconds without data loss
2. THE Reconstruction_Middleware SHALL process telemetry packets at rates from 1 packet per minute to 10 packets per second per entity
3. WHEN packets arrive out of sequence, THE Reconstruction_Middleware SHALL reorder packets based on timestamp before processing
4. WHEN duplicate packets are received within 5 seconds, THE Reconstruction_Middleware SHALL discard the duplicate packet
5. THE Reconstruction_Middleware SHALL maintain processing throughput of at least 100 packets per second across all tracked entities

### Requirement 8: Parse Telemetry Data Formats

**User Story:** As a system operator, I want the middleware to parse both JSON and NMEA telemetry formats, so that the system supports multiple LoRa device types.

#### Acceptance Criteria

1. WHEN a JSON_Telemetry packet is received, THE Reconstruction_Middleware SHALL parse the packet into a structured data object
2. WHEN an NMEA_Sentence is received, THE Reconstruction_Middleware SHALL parse the sentence according to NMEA 0183 specification
3. WHEN parsing fails due to fragmentation, THE Reconstruction_Middleware SHALL extract any valid fields present in the partial data
4. THE Reconstruction_Middleware SHALL support NMEA sentence types: $GPGGA, $GPRMC, $GPGLL, and $GPVTG
5. THE Reconstruction_Middleware SHALL support JSON_Telemetry with fields: entity_id, latitude, longitude, altitude, speed, heading, and timestamp

### Requirement 9: Format Telemetry Data for Output

**User Story:** As a system operator, I want the middleware to output reconstructed telemetry in valid format, so that the Dashboard can parse and display the data.

#### Acceptance Criteria

1. WHEN outputting JSON_Telemetry, THE Reconstruction_Middleware SHALL format the output as valid JSON with proper syntax
2. WHEN outputting NMEA_Sentence data, THE Reconstruction_Middleware SHALL format the output according to NMEA 0183 specification
3. FOR ALL valid telemetry objects, parsing the formatted output SHALL produce an equivalent structured data object (round-trip property)
4. WHEN formatting output, THE Reconstruction_Middleware SHALL include all required fields for the output format type
5. WHEN formatting output with Estimated_Data, THE Reconstruction_Middleware SHALL append metadata fields without breaking format compatibility

### Requirement 10: Log Reconstruction Events

**User Story:** As a system operator, I want the middleware to log reconstruction events, so that I can monitor system performance and troubleshoot issues.

#### Acceptance Criteria

1. WHEN a Fragmented_Packet is detected, THE Reconstruction_Middleware SHALL log the event with entity identifier, timestamp, and fragmentation type
2. WHEN state estimation is performed, THE Reconstruction_Middleware SHALL log the estimated Coordinate and confidence score
3. WHEN data structure reconstruction is performed, THE Reconstruction_Middleware SHALL log the original and reconstructed packet content
4. WHEN a Complete_Packet is received after Estimated_Data, THE Reconstruction_Middleware SHALL log the estimation error distance in meters
5. THE Reconstruction_Middleware SHALL output log entries in structured JSON format with severity levels: INFO, WARNING, and ERROR
