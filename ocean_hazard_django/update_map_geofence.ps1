# PowerShell script to update home_new.html with geofence circles

$filePath = "templates\main\home_new.html"
$content = Get-Content $filePath -Raw -Encoding UTF8

# Define the old code section
$oldCode = @"
const mapReports = {{ map_reports|safe }};
    const severityColors = {
        'critical': '#d32f2f',
        'high': '#f57c00',
        'medium': '#0288d1',
        'low': '#388e3c'
    };

    mapReports.forEach(report => {
        const marker = L.circleMarker([report.lat, report.lng], {
            radius: report.severity === 'critical' ? 12 : 8,
            fillColor: severityColors[report.severity] || '#0288d1',
            color: '#fff',
            weight: 2,
            opacity: 1,
            fillOpacity: 0.8
        });

        const popupContent = ``
            <div style="font-family: sans-serif; min-width: 250px;">
                <h4 style="color: `${severityColors[report.severity]}; margin: 0 0 0.5rem 0;">
                    `${report.hazard_type.toUpperCase()}
                </h4>
                <p style="margin: 0.25rem 0;"><strong>Location:</strong> `${report.location}</p>
                <p style="margin: 0.25rem 0;"><strong>Severity:</strong> `${report.severity}</p>
                <p style="margin: 0.25rem 0;"><strong>Source:</strong> `${report.source}</p>
                <p style="margin: 0.25rem 0;"><strong>Date:</strong> `${report.date}</p>
                <p style="margin: 0.5rem 0 0 0;">`${report.description}</p>
            </div>
        ``;

        marker.bindPopup(popupContent);
        marker._reportId = report.report_id;
        markers.addLayer(marker);
    });

    map.addLayer(markers);
"@

# Define the new code section
$newCode = @"
// Store geofence circles separately
    const geofenceCircles = [];
    let currentStatusFilter = 'verified'; // Default to verified only
    let currentHazardFilter = 'all';

    const mapReports = {{ map_reports|safe }};
    const severityColors = {
        'critical': '#d32f2f',
        'high': '#f57c00',
        'medium': '#0288d1',
        'low': '#388e3c'
    };

    // Function to check if report is verified
    function isReportVerified(report) {
        return report.source && report.source.includes('Verified');
    }

    // Function to add markers and geofence circles
    function addMarkersToMap(statusFilter = 'verified', hazardFilter = 'all') {
        // Clear existing markers and circles
        markers.clearLayers();
        geofenceCircles.forEach(circle => map.removeLayer(circle));
        geofenceCircles.length = 0;

        mapReports.forEach(report => {
            const isVerified = isReportVerified(report);
            
            // Apply status filter
            let shouldDisplay = false;
            if (statusFilter === 'all') {
                shouldDisplay = true;
            } else if (statusFilter === 'verified') {
                shouldDisplay = isVerified;
            } else if (statusFilter === 'unverified') {
                shouldDisplay = !isVerified;
            }
            
            // Apply hazard type filter
            if (hazardFilter !== 'all' && report.hazard_type !== hazardFilter) {
                shouldDisplay = false;
            }

            if (!shouldDisplay) return;

            // Determine colors based on verification status
            const circleColor = isVerified ? '#4CAF50' : '#FFC107';
            const circleStroke = isVerified ? '#2E7D32' : '#F57F17';
            
            // Add 5km geofence circle
            const geofenceCircle = L.circle([report.lat, report.lng], {
                radius: 5000,
                color: circleStroke,
                weight: 2,
                opacity: 0.6,
                fillColor: circleColor,
                fillOpacity: 0.1,
                dashArray: '8, 4'
            }).addTo(map);
            
            geofenceCircles.push(geofenceCircle);
            
            const statusBadge = isVerified ? 'â VERIFIED' : 'â³ PENDING';
            geofenceCircle.bindPopup(``
                <div style="text-align: center;">
                    <h4 style="color: `${circleStroke};">â  5 KM ALERT ZONE</h4>
                    <p><strong>Status:</strong> <span style="color: `${circleStroke};">`${statusBadge}</span></p>
                    <p><strong>Area:</strong> `${report.location}</p>
                    <p><strong>Hazard:</strong> `${report.hazard_type}</p>
                </div>
            ``);

            const marker = L.circleMarker([report.lat, report.lng], {
                radius: report.severity === 'critical' ? 12 : 8,
                fillColor: severityColors[report.severity] || '#0288d1',
                color: isVerified ? '#2E7D32' : '#F57F17',
                weight: 3,
                opacity: 1,
                fillOpacity: 0.9
            });

            const popupContent = ``
                <div style="font-family: sans-serif; min-width: 280px;">
                    <div style="background: `${circleColor}; color: white; padding: 6px 10px; margin: -10px -10px 10px -10px;">
                        <strong>`${statusBadge}</strong>
                    </div>
                    <h4 style="color: `${severityColors[report.severity]}; margin: 0 0 0.5rem 0;">
                        `${report.hazard_type.toUpperCase()}
                    </h4>
                    <p style="margin: 0.25rem 0;"><strong>Location:</strong> `${report.location}</p>
                    <p style="margin: 0.25rem 0;"><strong>Severity:</strong> `${report.severity}</p>
                    <p style="margin: 0.25rem 0;"><strong>Source:</strong> `${report.source}</p>
                    <p style="margin: 0.25rem 0;"><strong>Date:</strong> `${report.date}</p>
                    <p style="margin: 0.5rem 0 0 0;">`${report.description}</p>
                    <p style="margin: 0.5rem 0 0 0; font-size: 0.8rem; color: #666;">
                        ð¡ 5km alert zone active
                    </p>
                </div>
            ``;

            marker.bindPopup(popupContent);
            marker._reportId = report.report_id;
            marker._isVerified = isVerified;
            markers.addLayer(marker);
        });
    }

    // Initial load - show only verified reports
    addMarkersToMap('verified', 'all');
    map.addLayer(markers);
"@

# Replace the code
if ($content.Contains("const mapReports")) {
    $content = $content.Replace($oldCode, $newCode)
    $content | Out-File $filePath -Encoding UTF8 -NoNewline
    Write-Host "✓ Successfully updated home_new.html with geofence circles!"
} else {
    Write-Host "✗ Could not find the target code section"
}
