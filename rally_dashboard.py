import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import json
import re
import requests
import base64
from pathlib import Path

# Page Configuration
st.set_page_config(
    page_title="Rally Performance Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Professional Look
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    :root {
        --primary: #0F172A;
        --primary-light: #1E293B;
        --secondary: #3B82F6;
        --background: #F8FAFC;
        --surface: #FFFFFF;
        --text-primary: #1E293B;
        --text-secondary: #64748B;
        --border: #E2E8F0;
        --success: #10B981;
        --warning: #F59E0B;
        --danger: #EF4444;
        --info: #0EA5E9;
    }
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        color: var(--text-primary);
    }
    
    .stApp {
        background-color: var(--background);
    }
    
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: var(--primary);
        font-weight: 600;
        letter-spacing: -0.02em;
    }
    
    /* Cards */
    .metric-card {
        background: var(--surface);
        border-radius: 8px;
        padding: 24px;
        border: 1px solid var(--border);
        box-shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
        transition: all 0.2s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -1px rgb(0 0 0 / 0.1);
        border-color: var(--secondary);
    }
    
    /* Buttons */
    .stButton>button {
        background-color: var(--primary);
        color: white !important;
        border: 1px solid var(--primary);
        border-radius: 6px;
        padding: 0.5rem 1.5rem;
        font-weight: 500;
        transition: all 0.2s;
        box-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05);
    }
    
    .stButton>button:hover {
        background-color: var(--primary-light);
        border-color: var(--primary-light);
        transform: translateY(-1px);
        box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: var(--surface);
        border-right: 1px solid var(--border);
    }
    
    .stExpander {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        box-shadow: none;
    }
    
    /* Alert Styles */
    .stAlert {
        border-radius: 8px;
        border: 1px solid var(--border);
        background-color: var(--surface);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
        border-bottom-color: var(--border);
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border-radius: 4px 4px 0 0;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
        color: var(--text-secondary);
        font-weight: 500;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: transparent;
        color: var(--secondary);
        border-bottom: 2px solid var(--secondary);
    }
    
    .tooltip-icon {
        color: var(--text-secondary);
        cursor: help;
    }
    
    /* Custom utility classes */
    .text-success { color: var(--success); }
    .text-warning { color: var(--warning); }
    .text-danger { color: var(--danger); }
    .text-primary { color: var(--primary); }
    .text-secondary { color: var(--text-secondary); }
    .bg-surface { background-color: var(--surface); }
    .border-default { border: 1px solid var(--border); }
    
</style>
""", unsafe_allow_html=True)



# Elasticsearch Official Thresholds
THRESHOLDS = {
    'indexing': {
        'Mean Throughput': {
            'min': 10000, 
            'unit': 'docs/s', 
            'severity': 'critical', 
            'message': 'Indexing throughput is critically low',
            'ideal': '> 10,000 docs/s'
        },
        '99th percentile latency': {
            'max': 8000, 
            'unit': 'ms', 
            'severity': 'high', 
            'message': 'Indexing latency is too high',
            'ideal': '< 8,000 ms'
        },
        '50th percentile latency': {
            'max': 3000, 
            'unit': 'ms', 
            'severity': 'moderate', 
            'message': 'Median indexing latency is slightly elevated',
            'ideal': '< 3,000 ms'
        },
        'error rate': {
            'max': 0, 
            'unit': '%', 
            'severity': 'critical', 
            'message': 'Indexing errors detected',
            'ideal': '0%'
        }
    },
    'search': {
        '50th percentile latency': {
            'max': 50, 
            'unit': 'ms', 
            'severity': 'moderate', 
            'message': 'Search latency is slow',
            'ideal': '< 50 ms'
        },
        '90th percentile latency': {
            'max': 100, 
            'unit': 'ms', 
            'severity': 'high', 
            'message': 'Search latency is very slow',
            'ideal': '< 100 ms'
        },
        '99th percentile latency': {
            'max': 200, 
            'unit': 'ms', 
            'severity': 'high', 
            'message': '99th percentile search is critically slow',
            'ideal': '< 200 ms'
        },
        'Mean Throughput': {
            'min': 50, 
            'unit': 'ops/s', 
            'severity': 'moderate', 
            'message': 'Search throughput is low',
            'ideal': '> 50 ops/s'
        },
        'error rate': {
            'max': 0, 
            'unit': '%', 
            'severity': 'critical', 
            'message': 'Search errors detected',
            'ideal': '0%'
        }
    },
    'resources': {
        'Total Young Gen GC time': {
            'max': 30, 
            'unit': 's', 
            'severity': 'high', 
            'message': 'Young Gen GC time is excessive',
            'ideal': '< 30 s'
        },
        'Total Old Gen GC time': {
            'max': 1, 
            'unit': 's', 
            'severity': 'critical', 
            'message': 'Old Gen GC detected - memory pressure issue',
            'ideal': '< 1 s'
        },
        'Heap used for segments': {
            'max': 500, 
            'unit': 'MB', 
            'severity': 'moderate', 
            'message': 'Heap usage is high',
            'ideal': '< 500 MB'
        },
        'Cumulative indexing time of primary shards': {
            'max': 20, 
            'unit': 'min', 
            'severity': 'moderate', 
            'message': 'Indexing time is too long',
            'ideal': '< 20 min'
        },
        'Cumulative merge time of primary shards': {
            'max': 15, 
            'unit': 'min', 
            'severity': 'moderate', 
            'message': 'Merge operations are slow',
            'ideal': '< 15 min'
        }
    }
}

# Search tasks to monitor
SEARCH_TASKS = ['default', 'term', 'phrase', 'scroll', 'country_agg_cached', 'country_agg_uncached']

# Node.js API URL
EMAIL_API_URL = "http://localhost:3000/sendAlertEmail"

def parse_rally_file(content):
    """Parse Rally file and extract metrics"""
    lines = content.decode('utf-8').split('\n')
    metrics = {}
    
    for line in lines:
        match = re.match(r'\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|', line)
        if match:
            metric_name = match.group(1).strip()
            task_name = match.group(2).strip()
            value_str = match.group(3).strip()
            unit = match.group(4).strip()
            
            try:
                value = float(value_str)
                if task_name not in metrics:
                    metrics[task_name] = {}
                metrics[task_name][metric_name] = {
                    'value': value,
                    'unit': unit
                }
            except ValueError:
                continue
    
    return metrics

def check_thresholds(metrics):
    """Check thresholds and generate alerts"""
    alerts = []
    
    # Check indexing metrics
    if 'index-append' in metrics:
        for metric_name, threshold in THRESHOLDS['indexing'].items():
            if metric_name in metrics['index-append']:
                value = metrics['index-append'][metric_name]['value']
                
                if 'min' in threshold and value < threshold['min']:
                    alerts.append({
                        'severity': threshold['severity'],
                        'category': 'Indexing',
                        'metric': metric_name,
                        'task': 'index-append',
                        'current_value': value,
                        'threshold': threshold['min'],
                        'unit': threshold['unit'],
                        'message': threshold['message'],
                        'comparison': 'below',
                        'ideal': threshold['ideal']
                    })
                elif 'max' in threshold and value > threshold['max']:
                    alerts.append({
                        'severity': threshold['severity'],
                        'category': 'Indexing',
                        'metric': metric_name,
                        'task': 'index-append',
                        'current_value': value,
                        'threshold': threshold['max'],
                        'unit': threshold['unit'],
                        'message': threshold['message'],
                        'comparison': 'above',
                        'ideal': threshold['ideal']
                    })
    
    # Check search metrics
    for task in SEARCH_TASKS:
        if task in metrics:
            for metric_name, threshold in THRESHOLDS['search'].items():
                if metric_name in metrics[task]:
                    value = metrics[task][metric_name]['value']
                    
                    if 'min' in threshold and value < threshold['min']:
                        alerts.append({
                            'severity': threshold['severity'],
                            'category': 'Search',
                            'metric': metric_name,
                            'task': task,
                            'current_value': value,
                            'threshold': threshold['min'],
                            'unit': threshold['unit'],
                            'message': threshold['message'],
                            'comparison': 'below',
                            'ideal': threshold['ideal']
                        })
                    elif 'max' in threshold and value > threshold['max']:
                        alerts.append({
                            'severity': threshold['severity'],
                            'category': 'Search',
                            'metric': metric_name,
                            'task': task,
                            'current_value': value,
                            'threshold': threshold['max'],
                            'unit': threshold['unit'],
                            'message': threshold['message'],
                            'comparison': 'above',
                            'ideal': threshold['ideal']
                        })
    
    # Check resource metrics
    for metric_name, threshold in THRESHOLDS['resources'].items():
        for task, task_metrics in metrics.items():
            if metric_name in task_metrics:
                value = task_metrics[metric_name]['value']
                
                if 'max' in threshold and value > threshold['max']:
                    alerts.append({
                        'severity': threshold['severity'],
                        'category': 'Resources',
                        'metric': metric_name,
                        'task': task if task else 'System',
                        'current_value': value,
                        'threshold': threshold['max'],
                        'unit': threshold['unit'],
                        'message': threshold['message'],
                        'comparison': 'above',
                        'ideal': threshold['ideal']
                    })
                elif 'min' in threshold and value < threshold['min']:
                    alerts.append({
                        'severity': threshold['severity'],
                        'category': 'Resources',
                        'metric': metric_name,
                        'task': task if task else 'System',
                        'current_value': value,
                        'threshold': threshold['min'],
                        'unit': threshold['unit'],
                        'message': threshold['message'],
                        'comparison': 'below',
                        'ideal': threshold['ideal']
                    })
    
    return alerts

def send_email_alert(recipient_email, alerts):
    """Send email alert via Node.js API"""
    try:
        email_data = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'total_alerts': len(alerts),
            'critical_alerts': len([a for a in alerts if a['severity'] == 'critical']),
            'high_alerts': len([a for a in alerts if a['severity'] == 'high']),
            'moderate_alerts': len([a for a in alerts if a['severity'] == 'moderate']),
            'alerts_details': alerts
        }
        
        payload = {
            'to': recipient_email,
            'subject': f'Rally Performance Alert - {len(alerts)} Issues Detected',
            'data': email_data
        }
        
        response = requests.post(EMAIL_API_URL, json=payload, timeout=10)
        
        if response.status_code == 200:
            return True, "Email sent successfully"
        else:
            return False, f"Failed to send email: {response.text}"
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to email service. Ensure Node.js server is running on port 3000"
    except Exception as e:
        return False, f"Error sending email: {str(e)}"

def get_severity_badge(severity):
    """Return badge HTML based on severity"""
    styles = {
        'critical': 'background-color: #FEF2F2; color: #DC2626; border: 1px solid #FECACA;',
        'high': 'background-color: #FFF7ED; color: #C2410C; border: 1px solid #FFEDD5;',
        'moderate': 'background-color: #EFF6FF; color: #2563EB; border: 1px solid #DBEAFE;'
    }
    style = styles.get(severity, 'background-color: #F8FAFC; color: #64748B; border: 1px solid #E2E8F0;')
    return f'<span style="{style} padding: 4px 12px; border-radius: 9999px; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">{severity}</span>'

# Initialize session state
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_alerts' not in st.session_state:
    st.session_state.current_alerts = []
if 'current_metrics' not in st.session_state:
    st.session_state.current_metrics = {}

# Header Section
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    # Main Title
    st.markdown("""
        <div style='text-align: center; padding-bottom: 2rem;'>
            <h1 style='margin: 0; font-size: 2.5rem; font-weight: 700; color: #0F172A;'>Rally Performance</h1>
            <p style='margin-top: 0.5rem; font-size: 1.1rem; color: #64748B;'>
                Elasticsearch Benchmark Analysis & Monitoring
            </p>
        </div>
    """, unsafe_allow_html=True)


# Sidebar
with st.sidebar:
    st.markdown("## Configuration", unsafe_allow_html=True)
    st.markdown("<div style='height: 1px; background: #E2E8F0; margin: 10px 0 20px 0;'></div>", unsafe_allow_html=True)
    
    # Enhanced File Upload Section with Live Status
    st.markdown("### 📁 File Upload")
    uploaded_file = st.file_uploader("Upload Rally Results", type=['txt'], label_visibility="collapsed")
    
    # Live upload status indicator
    if uploaded_file is not None:
        file_size = uploaded_file.size / 1024  # Convert to KB
        st.markdown(f"""
        <div style="
            background: #EFF6FF;
            padding: 12px 16px;
            border-radius: 6px;
            margin-top: 10px;
            border: 1px solid #3B82F6;
        ">
            <p style="margin: 0; color: #1E40AF; font-size: 13px;">
                ✓ <strong>{uploaded_file.name}</strong><br>
                <span style="opacity: 0.8;">Size: {file_size:.2f} KB | Status: Ready</span>
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="
            background: #F8FAFC;
            padding: 20px 16px;
            border-radius: 6px;
            margin-top: 10px;
            border: 1px dashed #94A3B8;
            text-align: center;
        ">
            <p style="margin: 0; color: #64748B; font-size: 13px;">
                Drag and drop or click to upload<br>
                <span style="font-size: 11px;">Supports .txt files</span>
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<div style='height: 1px; background: #E2E8F0; margin: 20px 0;'></div>", unsafe_allow_html=True)
    st.markdown("### Dashboard Settings")
    show_alerts = st.checkbox("Display Alerts", value=True)
    show_charts = st.checkbox("Display Charts", value=True)
    show_history = st.checkbox("Display History", value=True)
    
    st.markdown("<div style='height: 1px; background: #E2E8F0; margin: 20px 0;'></div>", unsafe_allow_html=True)
    
    # Enhanced Email Notifications Section
    st.markdown("### 📧 Email Notifications")
    st.markdown("""
    <p style="font-size: 12px; color: #64748B; margin-bottom: 8px;">
        💡 Separate multiple emails with commas
    </p>
    """, unsafe_allow_html=True)
    
    recipient_email = st.text_area(
        "Recipient Emails",
        "anantawasthi773@gmail.com",
        height=80,
        label_visibility="collapsed",
        placeholder="e.g., email1@example.com, email2@example.com, email3@example.com"
    )
    
    # Show email count
    if recipient_email.strip():
        email_list = [email.strip() for email in recipient_email.split(',') if email.strip()]
        email_count = len(email_list)
        st.markdown(f"""
        <div style="
            background: #F8FAFC;
            padding: 8px 12px;
            border-radius: 4px;
            margin-bottom: 12px;
            border: 1px solid #E2E8F0;
        ">
            <p style="margin: 0; color: #475569; font-size: 12px;">
                📬 {email_count} recipient{'s' if email_count > 1 else ''} added
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    # Enhanced Send Button with better color
    if st.button("📨 Send Alert Email", use_container_width=True):
        if len(st.session_state.current_alerts) > 0:
            email_list = [email.strip() for email in recipient_email.split(',') if email.strip()]
            
            if not email_list:
                st.error("⚠️ Please enter at least one valid email address")
            else:
                with st.spinner(f"Sending email to {len(email_list)} recipient(s)..."):
                    success_count = 0
                    failed_emails = []
                    
                    for email in email_list:
                        success, message = send_email_alert(email, st.session_state.current_alerts)
                        if success:
                            success_count += 1
                        else:
                            failed_emails.append(email)
                    
                    if success_count == len(email_list):
                        st.markdown(f"<div style='padding: 10px; background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 4px; color: #065F46; font-size: 14px;'>✅ Email sent successfully to all {success_count} recipient(s)!</div>", unsafe_allow_html=True)
                    elif success_count > 0:
                        st.markdown(f"<div style='padding: 10px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 4px; color: #92400E; font-size: 14px;'>⚠️ Sent to {success_count}/{len(email_list)} recipients. Failed: {', '.join(failed_emails)}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='padding: 10px; background: #FEF2F2; border: 1px solid #FECACA; border-radius: 4px; color: #991B1B; font-size: 14px;'>❌ Failed to send emails. Please check email addresses.</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div style='padding: 10px; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 4px; color: #64748B; font-size: 14px;'>⚠️ No alerts to send</div>", unsafe_allow_html=True)
    
    
    st.markdown("<div style='height: 1px; background: #E2E8F0; margin: 20px 0;'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="
  background: #F1F5F9; 
  padding: 16px 20px; 
  border-radius: 6px; 
  border-left: 4px solid #3B82F6;
  font-family: 'Inter', sans-serif;
  color: #334155;
">
  <p style="margin: 0 0 10px 0; font-size: 13px; line-height: 1.6;">
    <strong style="color: #0F172A;">System Requirements:</strong><br>
    • Valid Rally benchmark output file
  </p>
  <p style="margin: 8px 0 0 0; font-size: 13px; line-height: 1.6;">
    <strong style="color: #0F172A;">Documentation:</strong><br>
    • <a href="https://esrally.readthedocs.io" target="_blank" style="color: #3B82F6; text-decoration: none; font-weight: 500;">Rally Docs</a><br>
    • <a href="https://elasticsearch-benchmarks.elastic.co" target="_blank" style="color: #3B82F6; text-decoration: none; font-weight: 500;">ES Benchmarks</a>
  </p>
</div>
    """, unsafe_allow_html=True)

# Main Content
if uploaded_file is not None:
    content = uploaded_file.read()
    metrics = parse_rally_file(content)
    alerts = check_thresholds(metrics)
    
    st.session_state.current_alerts = alerts
    st.session_state.current_metrics = metrics
    
    st.session_state.history.append({
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'filename': uploaded_file.name,
        'metrics': metrics,
        'alerts': alerts
    })
    
    # Summary Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card" style="border-top: 4px solid #3B82F6;">
            <p style='color: #64748B; margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;'>METRICS ANALYZED</p>
            <h1 style='color: #0F172A; margin: 8px 0 0 0; font-size: 32px; font-weight: 700;'>{len(metrics.get('index-append', {})) + len(metrics.get('default', {}))}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        critical_alerts = len([a for a in alerts if a['severity'] == 'critical'])
        st.markdown(f"""
        <div class="metric-card" style="border-top: 4px solid #EF4444;">
            <p style='color: #64748B; margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;'>CRITICAL ISSUES</p>
            <h1 style='color: #EF4444; margin: 8px 0 0 0; font-size: 32px; font-weight: 700;'>{critical_alerts}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        high_alerts = len([a for a in alerts if a['severity'] == 'high'])
        st.markdown(f"""
        <div class="metric-card" style="border-top: 4px solid #F97316;">
            <p style='color: #64748B; margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;'>HIGH PRIORITY</p>
            <h1 style='color: #F97316; margin: 8px 0 0 0; font-size: 32px; font-weight: 700;'>{high_alerts}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        moderate_alerts = len([a for a in alerts if a['severity'] == 'moderate'])
        st.markdown(f"""
        <div class="metric-card" style="border-top: 4px solid #EAB308;">
            <p style='color: #64748B; margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;'>MODERATE</p>
            <h1 style='color: #EAB308; margin: 8px 0 0 0; font-size: 32px; font-weight: 700;'>{moderate_alerts}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Alerts Section
    if show_alerts and len(alerts) > 0:
        st.header("Performance Alerts")
        
        for severity in ['critical', 'high', 'moderate']:
            severity_alerts = [a for a in alerts if a['severity'] == severity]
            if severity_alerts:
                st.markdown(f"### {severity.upper()} Issues ({len(severity_alerts)})")
                
                for alert in severity_alerts:
                    with st.expander(f"{alert['category']}: {alert['metric']} - {alert['task']}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Current Value:** `{alert['current_value']:.2f} {alert['unit']}`")
                            st.markdown(f"**Threshold:** `{alert['threshold']} {alert['unit']}`")
                            st.markdown(f"**Ideal Range:** `{alert['ideal']}`")
                        
                        with col2:
                            st.markdown(f"**Status:** Value is {alert['comparison']} threshold")
                            st.markdown(f"**Severity:** {get_severity_badge(alert['severity'])}", unsafe_allow_html=True)
                            st.markdown(f"**Message:** {alert['message']}")
                        
                        # Recommendation with tooltip
                        st.markdown(f"""
                        <div style='background: #F8FAFC; padding: 16px; border-radius: 6px; margin-top: 16px; border-left: 3px solid #64748B;'>
                            <strong>Recommendation:</strong> Value should be {'greater than' if alert['comparison'] == 'below' else 'less than'} 
                            {alert['threshold']} {alert['unit']} according to Elasticsearch official guidelines.
                            <br><br>
                            <strong>Expected:</strong> {alert['ideal']}<br>
                            <strong>Current:</strong> {alert['current_value']:.2f} {alert['unit']}<br>
                            <strong>Deviation:</strong> {abs(alert['current_value'] - alert['threshold']):.2f} {alert['unit']}
                        </div>
                        """, unsafe_allow_html=True)
    
    # Charts Section
    if show_charts:
        st.markdown("---")
        st.header("Performance Metrics")
        
        tab1, tab2, tab3 = st.tabs(["Indexing Performance", "Search Performance", "Resource Usage"])
        
        with tab1:
            if 'index-append' in metrics:
                col1, col2 = st.columns(2)
                
                with col1:
                    throughput_data = []
                    for metric in ['Min Throughput', 'Mean Throughput', 'Median Throughput', 'Max Throughput']:
                        if metric in metrics['index-append']:
                            throughput_data.append({
                                'Metric': metric.replace(' Throughput', ''),
                                'Value': metrics['index-append'][metric]['value']
                            })
                    
                    if throughput_data:
                        df_throughput = pd.DataFrame(throughput_data)
                        fig = px.bar(df_throughput, x='Metric', y='Value', 
                                    title='Indexing Throughput (docs/s)',
                                    color_discrete_sequence=['#0F172A'])
                        fig.add_hline(y=10000, line_dash="dash", line_color="#EF4444", 
                                    annotation_text="Threshold: 10,000 docs/s")
                        fig.update_layout(
                            plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)',
                            font=dict(color='#1E293B', family='Inter'),
                            xaxis_title="",
                            bargap=0.4
                        )
                        st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    latency_data = []
                    for metric in ['50th percentile latency', '90th percentile latency', '99th percentile latency']:
                        if metric in metrics['index-append']:
                            latency_data.append({
                                'Percentile': metric.replace(' percentile latency', 'th'),
                                'Latency (ms)': metrics['index-append'][metric]['value']
                            })
                    
                    if latency_data:
                        df_latency = pd.DataFrame(latency_data)
                        fig = px.line(df_latency, x='Percentile', y='Latency (ms)',
                                    title='Indexing Latency',
                                    markers=True,
                                    color_discrete_sequence=['#3B82F6'])
                        fig.update_layout(
                            plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)',
                            font=dict(color='#1E293B', family='Inter')
                        )
                        st.plotly_chart(fig, use_container_width=True)
        
        with tab2:
            search_latency_data = []
            for task in SEARCH_TASKS:
                if task in metrics and '50th percentile latency' in metrics[task]:
                    search_latency_data.append({
                        'Task': task,
                        'Latency (ms)': metrics[task]['50th percentile latency']['value']
                    })
            
            if search_latency_data:
                df_search = pd.DataFrame(search_latency_data)
                fig = px.bar(df_search, x='Task', y='Latency (ms)',
                            title='Search Latency Comparison (50th percentile)',
                            color_discrete_sequence=['#3B82F6'])
                fig.add_hline(y=50, line_dash="dash", line_color="#EF4444",
                            annotation_text="Threshold: 50ms")
                fig.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#1E293B', family='Inter'),
                    xaxis_title="",
                    bargap=0.4
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            col1, col2 = st.columns(2)
            
            with col1:
                gc_data = []
                for task, task_metrics in metrics.items():
                    if 'Total Young Gen GC time' in task_metrics:
                        gc_data.append({
                            'Type': 'Young Gen',
                            'Time (s)': task_metrics['Total Young Gen GC time']['value']
                        })
                        break
                for task, task_metrics in metrics.items():
                    if 'Total Old Gen GC time' in task_metrics:
                        gc_data.append({
                            'Type': 'Old Gen',
                            'Time (s)': task_metrics['Total Old Gen GC time']['value']
                        })
                        break
                
                if gc_data:
                    df_gc = pd.DataFrame(gc_data)
                    fig = px.pie(df_gc, values='Time (s)', names='Type',
                                title='Garbage Collection Time Distribution',
                                color_discrete_sequence=['#0F172A', '#64748B', '#94A3B8'])
                    fig.update_layout(
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(color='#1E293B', family='Inter')
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                size_data = []
                for task, task_metrics in metrics.items():
                    if 'Dataset size' in task_metrics:
                        size_data.append({
                            'Type': 'Dataset',
                            'Size (GB)': task_metrics['Dataset size']['value']
                        })
                    if 'Store size' in task_metrics:
                        size_data.append({
                            'Type': 'Store',
                            'Size (GB)': task_metrics['Store size']['value']
                        })
                        break
                
                if size_data:
                    df_size = pd.DataFrame(size_data)
                    fig = px.bar(df_size, x='Type', y='Size (GB)',
                                title='Data Size Metrics',
                                color='Type',
                                color_discrete_sequence=['#0F172A', '#64748B'])
                    fig.update_layout(
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(color='#1E293B', family='Inter'),
                        xaxis_title="",
                        showlegend=False
                    )
                    st.plotly_chart(fig, use_container_width=True)
    
    # History Section
    if show_history and len(st.session_state.history) > 1:
        st.markdown("---")
        st.header("Historical Comparison")
        
        history_df_data = []
        for idx, run in enumerate(st.session_state.history[-5:]):
            if 'index-append' in run['metrics'] and 'Mean Throughput' in run['metrics']['index-append']:
                history_df_data.append({
                    'Run': f"Run {idx+1}",
                    'Timestamp': run['timestamp'],
                    'Throughput': run['metrics']['index-append']['Mean Throughput']['value'],
                    'Alerts': len(run['alerts'])
                })
        
        if history_df_data:
            df_history = pd.DataFrame(history_df_data)
            
            col1, col2 = st.columns(2)
            with col1:
                fig = px.line(df_history, x='Run', y='Throughput',
                            title='Indexing Throughput Trend',
                            markers=True,
                            color_discrete_sequence=['#3B82F6'])
                fig.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#1E293B', family='Inter')
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = px.line(df_history, x='Run', y='Alerts',
                            title='Alerts Trend',
                            markers=True,
                            color_discrete_sequence=['#F59E0B'])
                fig.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#1E293B', family='Inter')
                )
                st.plotly_chart(fig, use_container_width=True)
    
    # Export functionality
    st.markdown("---")
    st.header("Export Results")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Download Full Report", use_container_width=True):
            report_data = {
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'metrics': metrics,
                'alerts': alerts,
                'summary': {
                    'total_alerts': len(alerts),
                    'critical': len([a for a in alerts if a['severity'] == 'critical']),
                    'high': len([a for a in alerts if a['severity'] == 'high']),
                    'moderate': len([a for a in alerts if a['severity'] == 'moderate'])
                }
            }
            st.download_button(
                label="Download JSON",
                data=json.dumps(report_data, indent=2),
                file_name=f"rally_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )
    
    with col2:
        if st.button("Export Alerts CSV", use_container_width=True):
            if alerts:
                df_alerts = pd.DataFrame(alerts)
                csv = df_alerts.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"alerts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
    
    with col3:
        if st.button("Clear History", use_container_width=True):
            st.session_state.history = []
            st.session_state.current_alerts = []
            st.session_state.current_metrics = {}
            st.success("History cleared")
            st.rerun()
    
    # Performance Score
    st.markdown("---")
    st.header("Performance Score")
    
    # Calculate score based on alerts
    total_possible_points = 100
    points_deducted = len([a for a in alerts if a['severity'] == 'critical']) * 20
    points_deducted += len([a for a in alerts if a['severity'] == 'high']) * 10
    points_deducted += len([a for a in alerts if a['severity'] == 'moderate']) * 5
    
    score = max(0, total_possible_points - points_deducted)
    
    # Score gauge
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Overall Performance Score", 'font': {'size': 24, 'color': '#0F172A'}},
        delta={'reference': 80, 'increasing': {'color': "#10B981"}, 'decreasing': {'color': "#EF4444"}},
        gauge={
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#000000"},
            'bar': {'color': "#3B82F6"},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 2,
            'bordercolor': "#E2E8F0",
            'steps': [
                {'range': [0, 50], 'color': '#F1F5F9'},
                {'range': [50, 75], 'color': '#E2E8F0'},
                {'range': [75, 100], 'color': '#CBD5E1'}
            ],
            'threshold': {
                'line': {'color': "#10B981", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': "#1E293B", 'family': "Inter"},
        height=300
    )
    
    st.plotly_chart(fig, use_container_width=True)
   
    # Score interpretation
    if score >= 90:
        st.markdown("<div style='padding: 16px; background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 6px; color: #065F46;'><strong>Excellent performance!</strong> System is operating within optimal parameters.</div>", unsafe_allow_html=True)
    elif score >= 75:
        st.markdown("<div style='padding: 16px; background: #F0F9FF; border: 1px solid #BAE6FD; border-radius: 6px; color: #0369A1;'><strong>Good performance</strong> with minor issues. Review moderate alerts.</div>", unsafe_allow_html=True)
    elif score >= 50:
        st.markdown("<div style='padding: 16px; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px; color: #92400E;'><strong>Average performance.</strong> Multiple issues require attention.</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='padding: 16px; background: #FEF2F2; border: 1px solid #FECACA; border-radius: 6px; color: #991B1B;'><strong>Poor performance.</strong> Critical issues detected. Immediate action required.</div>", unsafe_allow_html=True)
    
    # Detailed Metrics Table
    st.markdown("---")
    st.header("Detailed Metrics")
    
    # Create comprehensive metrics table
    metrics_table = []
    for task, task_metrics in metrics.items():
        for metric_name, metric_data in task_metrics.items():
            # Check if this metric has a threshold
            threshold_info = None
            ideal_value = "N/A"
            status = "OK"
            
            for category, thresholds in THRESHOLDS.items():
                if metric_name in thresholds:
                    threshold_info = thresholds[metric_name]
                    ideal_value = threshold_info['ideal']
                    
                    if 'min' in threshold_info:
                        status = "PASS" if metric_data['value'] >= threshold_info['min'] else "FAIL"
                    elif 'max' in threshold_info:
                        status = "PASS" if metric_data['value'] <= threshold_info['max'] else "FAIL"
                    break
            
            metrics_table.append({
                'Task': task,
                'Metric': metric_name,
                'Value': f"{metric_data['value']:.2f}",
                'Unit': metric_data['unit'],
                'Ideal': ideal_value,
                'Status': status
            })
    
    if metrics_table:
        df_metrics = pd.DataFrame(metrics_table)
        
        # Add filtering
        st.markdown("### Filter Metrics")
        col1, col2 = st.columns(2)
        
        with col1:
            filter_task = st.multiselect(
                "Filter by Task",
                options=df_metrics['Task'].unique(),
                default=df_metrics['Task'].unique()
            )
        
        with col2:
            filter_status = st.multiselect(
                "Filter by Status",
                options=['PASS', 'FAIL', 'OK'],
                default=['PASS', 'FAIL', 'OK']
            )
        
        # Apply filters
        filtered_df = df_metrics[
            (df_metrics['Task'].isin(filter_task)) &
            (df_metrics['Status'].isin(filter_status))
        ]
        
        # Display table with color coding
        def color_status(val):
            if val == 'PASS':
                return 'background-color: #ECFDF5; color: #065F46; font-weight: 600;'
            elif val == 'FAIL':
                return 'background-color: #FEF2F2; color: #991B1B; font-weight: 600;'
            else:
                return 'color: #475569'
        
        styled_df = filtered_df.style.applymap(color_status, subset=['Status'])
        st.dataframe(styled_df, use_container_width=True, height=400)
    
    # Comparison with previous run
    if len(st.session_state.history) > 1:
        st.markdown("---")
        st.header("Comparison with Previous Run")
        
        current_run = st.session_state.history[-1]
        previous_run = st.session_state.history[-2]
        
        col1, col2, col3 = st.columns(3)
        
        # Compare throughput
        if 'index-append' in current_run['metrics'] and 'index-append' in previous_run['metrics']:
            if 'Mean Throughput' in current_run['metrics']['index-append'] and 'Mean Throughput' in previous_run['metrics']['index-append']:
                current_throughput = current_run['metrics']['index-append']['Mean Throughput']['value']
                previous_throughput = previous_run['metrics']['index-append']['Mean Throughput']['value']
                throughput_change = ((current_throughput - previous_throughput) / previous_throughput) * 100
                
                with col1:
                    st.metric(
                        label="Throughput Change",
                        value=f"{current_throughput:.0f} docs/s",
                        delta=f"{throughput_change:+.1f}%"
                    )
        
        # Compare alerts
        alert_change = len(current_run['alerts']) - len(previous_run['alerts'])
        with col2:
            st.metric(
                label="Alert Count Change",
                value=len(current_run['alerts']),
                delta=f"{alert_change:+d}",
                delta_color="inverse"
            )
        
        # Compare critical alerts
        current_critical = len([a for a in current_run['alerts'] if a['severity'] == 'critical'])
        previous_critical = len([a for a in previous_run['alerts'] if a['severity'] == 'critical'])
        critical_change = current_critical - previous_critical
        
        with col3:
            st.metric(
                label="Critical Alerts Change",
                value=current_critical,
                delta=f"{critical_change:+d}",
                delta_color="inverse"
            )

else:
    # Welcome screen
    st.markdown("""
    <div style='text-align: center; padding: 60px 20px;'>
        <div style='display:inline-block; padding: 16px; background-color: #EFF6FF; border-radius: 50%; margin-bottom: 24px;'>
            <span style='font-size: 48px;'>📈</span>
        </div>
        <h1 style='color: #0F172A; margin-bottom: 16px;'>Welcome to Rally Dashboard</h1>
        <p style='font-size: 18px; color: #64748B; margin-bottom: 40px; max-width: 600px; margin-left: auto; margin-right: auto;'>
            Advanced Elasticsearch benchmark analysis system. Upload your rally results to get started.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Feature cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card" style='text-align: center;'>
            <div style='font-size: 24px; margin-bottom: 12px;'>⚡</div>
            <h3 style='font-size: 16px; margin-bottom: 8px; color: #0F172A;'>Real-time Monitoring</h3>
            <p style='font-size: 14px; color: #64748B; margin: 0;'>Instant threshold checking and alerts</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card" style='text-align: center;'>
            <div style='font-size: 24px; margin-bottom: 12px;'>📊</div>
            <h3 style='font-size: 16px; margin-bottom: 8px; color: #0F172A;'>Visual Analytics</h3>
            <p style='font-size: 14px; color: #64748B; margin: 0;'>Interactive charts and comparisons</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card" style='text-align: center;'>
            <div style='font-size: 24px; margin-bottom: 12px;'>🕰️</div>
            <h3 style='font-size: 16px; margin-bottom: 8px; color: #0F172A;'>Historical Trends</h3>
            <p style='font-size: 14px; color: #64748B; margin: 0;'>Track performance over time</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="metric-card" style='text-align: center;'>
            <div style='font-size: 24px; margin-bottom: 12px;'>📧</div>
            <h3 style='font-size: 16px; margin-bottom: 8px; color: #0F172A;'>Email Alerts</h3>
            <p style='font-size: 14px; color: #64748B; margin: 0;'>Automated notifications</p>
        </div>
        """, unsafe_allow_html=True)
    
    
    # Key features list
    st.markdown("""
    <div style='max-width: 900px; margin: 60px auto 0;'>
        <h3 style='text-align: center; margin-bottom: 32px; color: #0F172A;'>Key Features</h3>
        <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 24px;'>
            <div style='background: #FFFFFF; padding: 20px; border-radius: 8px; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(0,0,0,0.05); display: flex; align-items: start; gap: 12px;'>
                <div style='color: #3B82F6;'>🔹</div>
                <div>
                    <strong style='color: #0F172A; display: block; margin-bottom: 4px;'>Indexing Analysis</strong>
                    <span style='color: #64748B; font-size: 14px; line-height: 1.5;'>Monitor throughput, latency, and error rates with precise threshold tracking.</span>
                </div>
            </div>
            <div style='background: #FFFFFF; padding: 20px; border-radius: 8px; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(0,0,0,0.05); display: flex; align-items: start; gap: 12px;'>
                <div style='color: #3B82F6;'>🔹</div>
                <div>
                    <strong style='color: #0F172A; display: block; margin-bottom: 4px;'>Search Performance</strong>
                    <span style='color: #64748B; font-size: 14px; line-height: 1.5;'>Track query speed across multiple tasks including term, phrase, and aggregations.</span>
                </div>
            </div>
            <div style='background: #FFFFFF; padding: 20px; border-radius: 8px; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(0,0,0,0.05); display: flex; align-items: start; gap: 12px;'>
                <div style='color: #3B82F6;'>🔹</div>
                <div>
                    <strong style='color: #0F172A; display: block; margin-bottom: 4px;'>Resource Monitoring</strong>
                    <span style='color: #64748B; font-size: 14px; line-height: 1.5;'>Analyze Garbage Collection (GC) time, heap usage, and system resources.</span>
                </div>
            </div>
            <div style='background: #FFFFFF; padding: 20px; border-radius: 8px; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(0,0,0,0.05); display: flex; align-items: start; gap: 12px;'>
                <div style='color: #3B82F6;'>🔹</div>
                <div>
                    <strong style='color: #0F172A; display: block; margin-bottom: 4px;'>Performance Scoring</strong>
                    <span style='color: #64748B; font-size: 14px; line-height: 1.5;'>Get a calculated health score (0-100) based on critical and high severity issues.</span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown(f"""
    <div style='text-align: center; padding: 32px; margin-top: 24px;'>
        <p style='margin: 0; font-size: 14px; color: #1E293B; font-weight: 500;'>
            Made with <span style='color: #EF4444;'>♥</span> by Anant
        </p>
        <p style='margin-top: 8px; font-size: 13px; color: #64748B;'>
            Rally Performance Dashboard • v1.1 • Professional Edition
        </p>
    </div>
    """, unsafe_allow_html=True)