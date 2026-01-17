const express = require('express');
const nodemailer = require('nodemailer');
const bodyParser = require('body-parser');
const cors = require('cors');
require('dotenv').config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(bodyParser.json());
app.use(cors());

// Email configuration
// Email configuration
const transporter = nodemailer.createTransport({
    host: 'smtp.gmail.com',
    port: 587,
    secure: false, // true for 465, false for other ports
    auth: {
        user: process.env.EMAIL_USER,
        pass: process.env.EMAIL_PASS
    }
});

//sevrity 
const severityConfig = {
    critical: { color: '#FF0000', priority: 'high', emoji: '🔴' },
    high: { color: '#FF6B00', priority: 'high', emoji: '🟠' },
    moderate: { color: '#FFA500', priority: 'normal', emoji: '🟡' }
};

// HTML Email Template Generator
function generateEmailHTML(data) {
    const { timestamp, total_alerts, critical_alerts, high_alerts, moderate_alerts, alerts_details } = data;

    let alertsHTML = '';

    // Severity 
    ['critical', 'high', 'moderate'].forEach(severity => {
        const severityAlerts = alerts_details.filter(a => a.severity === severity);
        if (severityAlerts.length > 0) {
            const config = severityConfig[severity];
            alertsHTML += `
                <div style="margin: 20px 0; padding: 15px; background-color: ${config.color}15; border-left: 4px solid ${config.color}; border-radius: 5px;">
                    <h3 style="color: ${config.color}; margin: 0 0 10px 0;">${config.emoji} ${severity.toUpperCase()} Issues (${severityAlerts.length})</h3>
            `;

            severityAlerts.forEach(alert => {
                alertsHTML += `
                    <div style="background: white; padding: 12px; margin: 10px 0; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                        <h4 style="margin: 0 0 8px 0; color: #333;">⚠️ ${alert.category}: ${alert.metric}</h4>
                        <table style="width: 100%; font-size: 14px;">
                            <tr>
                                <td style="padding: 4px; color: #666;"><strong>Task:</strong></td>
                                <td style="padding: 4px;">${alert.task}</td>
                            </tr>
                            <tr>
                                <td style="padding: 4px; color: #666;"><strong>Current Value:</strong></td>
                                <td style="padding: 4px;"><code style="background: #f5f5f5; padding: 2px 6px; border-radius: 3px;">${alert.current_value.toFixed(2)} ${alert.unit}</code></td>
                            </tr>
                            <tr>
                                <td style="padding: 4px; color: #666;"><strong>Threshold:</strong></td>
                                <td style="padding: 4px;"><code style="background: #f5f5f5; padding: 2px 6px; border-radius: 3px;">${alert.threshold} ${alert.unit}</code></td>
                            </tr>
                            <tr>
                                <td style="padding: 4px; color: #666;"><strong>Issue:</strong></td>
                                <td style="padding: 4px; color: ${config.color};">${alert.message}</td>
                            </tr>
                            <tr>
                                <td style="padding: 4px; color: #666;"><strong>Recommendation:</strong></td>
                                <td style="padding: 4px;">Value should be ${alert.comparison === 'below' ? '>' : '<'} ${alert.threshold} ${alert.unit} (Elasticsearch Official Guidelines)</td>
                            </tr>
                        </table>
                    </div>
                `;
            });

            alertsHTML += `</div>`;
        }
    });

    // Final HTML email structure
    return `
        <div style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="text-align: center; color: #333;">🚨 Rally Alert Summary</h2>
            <p><strong>Generated on:</strong> ${timestamp}</p>
            <hr/>
            <h3>Total Alerts: ${total_alerts}</h3>
            <ul>
                <li>🔴 Critical: ${critical_alerts}</li>
                <li>🟠 High: ${high_alerts}</li>
                <li>🟡 Moderate: ${moderate_alerts}</li>
            </ul>
            ${alertsHTML}
            <hr/>
            <p style="text-align: center; font-size: 12px; color: #777;">This is an automated alert email — Please do not reply.</p>
        </div>
    `;
}


// API Endpoint to send email
app.post('/sendAlertEmail', async (req, res) => {
    try {
        const { to, subject, data } = req.body;

        if (!to || !subject || !data) {
            return res.status(400).json({ message: 'Missing required fields: to, subject, or data' });
        }

        const mailOptions = {
            from: 'your-email@gmail.com',
            to,
            subject,
            html: generateEmailHTML(data),
            priority: 'high'
        };

        const info = await transporter.sendMail(mailOptions);
        console.log('Email sent:', info.response);

        res.status(200).json({ message: 'Alert email sent successfully!' });
    } catch (error) {
        console.error('Error sending email:', error);
        res.status(500).json({ message: 'Error sending email', error });
    }
});

app.listen(PORT, () => {
    console.log(`Email service running on port ${PORT}`);
});