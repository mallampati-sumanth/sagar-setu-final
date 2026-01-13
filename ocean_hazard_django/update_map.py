# Python script to update home_new.html with geofence circles
import re

file_path = "templates/main/home_new.html"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace the marker creation section
old_pattern = r"mapReports\.forEach\(report => \{[\s\S]*?\}\);\s*map\.addLayer\(markers\);"

new_code = """// Function to check if report is verified
    function isReportVerified(report) {
        return report.source && report.source.includes('Verified');
    }

    // Store geofence circles
    const geofenceCircles = [];
    let currentStatusFilter = 'verified';
    let currentHazardFilter = 'all';

    // Function to add markers and geofence circles
    function addMarkersToMap(statusFilter = 'verified', hazardFilter = 'all') {
        markers.clearLayers();
        geofenceCircles.forEach(circle => map.removeLayer(circle));
        geofenceCircles.length = 0;

        mapReports.forEach(report => {
            const isVerified = isReportVerified(report);
            
            // Apply filters
            let shouldDisplay = false;
            if (statusFilter === 'all') {
                shouldDisplay = true;
            } else if (statusFilter === 'verified') {
                shouldDisplay = isVerified;
            } else if (statusFilter === 'unverified') {
                shouldDisplay = !isVerified;
            }
            
            if (hazardFilter !== 'all' && report.hazard_type !== hazardFilter) {
                shouldDisplay = false;
            }

            if (!shouldDisplay) return;

            // Colors based on verification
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
            
            const statusBadge = isVerified ? '✓ VERIFIED' : '⏳ PENDING';
            geofenceCircle.bindPopup(`
                <div style="text-align: center;">
                    <h4 style="color: ${circleStroke};">⚠ 5 KM ALERT ZONE</h4>
                    <p><strong>Status:</strong> <span style="color: ${circleStroke};">${statusBadge}</span></p>
                    <p><strong>Area:</strong> ${report.location}</p>
                    <p><strong>Hazard:</strong> ${report.hazard_type}</p>
                </div>
            `);

            // Create marker
            const marker = L.circleMarker([report.lat, report.lng], {
                radius: report.severity === 'critical' ? 12 : 8,
                fillColor: severityColors[report.severity] || '#0288d1',
                color: isVerified ? '#2E7D32' : '#F57F17',
                weight: 3,
                opacity: 1,
                fillOpacity: 0.9
            });

            const popupContent = `
                <div style="font-family: sans-serif; min-width: 280px;">
                    <div style="background: ${circleColor}; color: white; padding: 6px 10px; margin: -10px -10px 10px -10px;">
                        <strong>${statusBadge}</strong>
                    </div>
                    <h4 style="color: ${severityColors[report.severity]}; margin: 0 0 0.5rem 0;">
                        ${report.hazard_type.toUpperCase()}
                    </h4>
                    <p style="margin: 0.25rem 0;"><strong>Location:</strong> ${report.location}</p>
                    <p style="margin: 0.25rem 0;"><strong>Severity:</strong> ${report.severity}</p>
                    <p style="margin: 0.25rem 0;"><strong>Source:</strong> ${report.source}</p>
                    <p style="margin: 0.25rem 0;"><strong>Date:</strong> ${report.date}</p>
                    <p style="margin: 0.5rem 0 0 0;">${report.description}</p>
                    <p style="margin: 0.5rem 0 0 0; font-size: 0.8rem; color: #666;">
                        🛡 5km alert zone active
                    </p>
                </div>
            `;

            marker.bindPopup(popupContent);
            marker._reportId = report.report_id;
            marker._isVerified = isVerified;
            markers.addLayer(marker);
        });
    }

    // Initial load - show only verified reports
    addMarkersToMap('verified', 'all');
    map.addLayer(markers);"""

content = re.sub(old_pattern, new_code, content, count=1)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("✓ Successfully updated home_new.html with geofence circles!")
