"""
Support Ticket System - Databricks App
A simple support ticket management system backed by Lakebase Postgres.

Features:
- View all support tickets with filtering
- Statistics dashboard
- Select a ticket and view its messages
- Create new tickets with priority and category
- Add messages to existing tickets
- Update ticket status, priority, and category
"""

import os
import streamlit as st
from datetime import datetime
import lakebase

# Page configuration
st.set_page_config(
    page_title="Support Ticket System",
    page_icon="🎫",
    layout="wide"
)

# Initialize session state
if "selected_ticket" not in st.session_state:
    st.session_state.selected_ticket = None
if "view_mode" not in st.session_state:
    st.session_state.view_mode = "list"  # "list", "detail", or "stats"

# Database schema migration (adds priority and category columns if they don't exist)
def migrate_database():
    """Add priority and category columns to tickets table if they don't exist."""
    try:
        # Check if columns exist by trying to select them
        lakebase.run_query("SELECT priority, category FROM tickets LIMIT 1")
    except Exception:
        # Columns don't exist, add them
        try:
            lakebase.run_write(
                "ALTER TABLE tickets ADD COLUMN priority VARCHAR(20) DEFAULT 'medium'"
            )
            lakebase.run_write(
                "ALTER TABLE tickets ADD COLUMN category VARCHAR(50) DEFAULT 'general'"
            )
            # Update existing tickets with default values
            lakebase.run_write(
                "UPDATE tickets SET priority = 'medium', category = 'general' WHERE priority IS NULL"
            )
        except Exception as e:
            # Columns might already exist from a previous run
            pass

# Run migration on startup
migrate_database()


def get_all_tickets(status_filter=None, priority_filter=None, category_filter=None):
    """Retrieve all tickets from the database with optional filters."""
    query = """
        SELECT ticket_id, title, status, priority, category, created_by, created_at,
               (SELECT COUNT(*) FROM ticket_messages WHERE ticket_id = tickets.ticket_id) as message_count
        FROM tickets
        WHERE 1=1
    """
    params = []
    
    if status_filter and status_filter != "All":
        query += " AND status = %s"
        params.append(status_filter)
    
    if priority_filter and priority_filter != "All":
        query += " AND priority = %s"
        params.append(priority_filter)
    
    if category_filter and category_filter != "All":
        query += " AND category = %s"
        params.append(category_filter)
    
    query += " ORDER BY created_at DESC"
    
    return lakebase.run_query(query, tuple(params) if params else None)


def get_ticket_messages(ticket_id):
    """Retrieve all messages for a specific ticket."""
    return lakebase.run_query(
        """
        SELECT message_id, message_text, author, created_at
        FROM ticket_messages
        WHERE ticket_id = %s
        ORDER BY created_at ASC
        """,
        (ticket_id,)
    )


def get_ticket_details(ticket_id):
    """Get details of a specific ticket."""
    result = lakebase.run_query(
        "SELECT ticket_id, title, status, priority, category, created_by, created_at FROM tickets WHERE ticket_id = %s",
        (ticket_id,)
    )
    return result[0] if result else None


def get_ticket_statistics():
    """Get ticket statistics for dashboard."""
    stats = {}
    
    # Total tickets by status
    status_counts = lakebase.run_query(
        "SELECT status, COUNT(*) as count FROM tickets GROUP BY status ORDER BY count DESC"
    )
    stats['status_counts'] = status_counts
    
    # Total tickets by priority
    priority_counts = lakebase.run_query(
        "SELECT priority, COUNT(*) as count FROM tickets GROUP BY priority ORDER BY count DESC"
    )
    stats['priority_counts'] = priority_counts
    
    # Total tickets by category  
    category_counts = lakebase.run_query(
        "SELECT category, COUNT(*) as count FROM tickets GROUP BY category ORDER BY count DESC"
    )
    stats['category_counts'] = category_counts
    
    # Total tickets and messages
    totals = lakebase.run_query(
        "SELECT COUNT(*) as total_tickets, (SELECT COUNT(*) FROM ticket_messages) as total_messages FROM tickets"
    )
    stats['totals'] = totals[0] if totals else {'total_tickets': 0, 'total_messages': 0}
    
    # Recent activity (tickets created in last 7 days)
    recent = lakebase.run_query(
        "SELECT COUNT(*) as recent_tickets FROM tickets WHERE created_at > NOW() - INTERVAL '7 days'"
    )
    stats['recent_tickets'] = recent[0]['recent_tickets'] if recent else 0
    
    return stats


def create_ticket(title, created_by, priority="medium", category="general"):
    """Create a new ticket."""
    lakebase.run_write(
        "INSERT INTO tickets (title, status, priority, category, created_by) VALUES (%s, %s, %s, %s, %s)",
        (title, "open", priority, category, created_by)
    )


def add_message(ticket_id, message_text, author):
    """Add a message to a ticket."""
    lakebase.run_write(
        "INSERT INTO ticket_messages (ticket_id, message_text, author) VALUES (%s, %s, %s)",
        (ticket_id, message_text, author)
    )


def update_ticket_status(ticket_id, new_status):
    """Update the status of a ticket."""
    lakebase.run_write(
        "UPDATE tickets SET status = %s WHERE ticket_id = %s",
        (new_status, ticket_id)
    )


def update_ticket_priority(ticket_id, new_priority):
    """Update the priority of a ticket."""
    lakebase.run_write(
        "UPDATE tickets SET priority = %s WHERE ticket_id = %s",
        (new_priority, ticket_id)
    )


def update_ticket_category(ticket_id, new_category):
    """Update the category of a ticket."""
    lakebase.run_write(
        "UPDATE tickets SET category = %s WHERE ticket_id = %s",
        (new_category, ticket_id)
    )


def get_status_color(status):
    """Return a color for the given status."""
    colors = {
        "open": "🔴",
        "in_progress": "🟡",
        "resolved": "🟢",
        "closed": "⚫"
    }
    return colors.get(status, "⚪")


def get_priority_emoji(priority):
    """Return an emoji for the given priority."""
    emojis = {
        "high": "🔥",
        "medium": "⚡",
        "low": "💤"
    }
    return emojis.get(priority, "⚪")


def get_category_emoji(category):
    """Return an emoji for the given category."""
    emojis = {
        "technical": "🔧",
        "billing": "💰",
        "feature_request": "✨",
        "general": "📋",
        "bug": "🐛",
        "documentation": "📚"
    }
    return emojis.get(category, "📋")


# Main app layout
st.title("🎫 Support Ticket System")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("Navigation")
    
    if st.button("📋 View All Tickets", use_container_width=True):
        st.session_state.view_mode = "list"
        st.session_state.selected_ticket = None
        st.rerun()
    
    if st.button("📊 View Statistics", use_container_width=True):
        st.session_state.view_mode = "stats"
        st.session_state.selected_ticket = None
        st.rerun()
    
    st.markdown("---")
    st.header("➕ Create New Ticket")
    
    with st.form("new_ticket_form"):
        new_title = st.text_input("Ticket Title", placeholder="Brief description of the issue")
        new_created_by = st.text_input("Your Email", placeholder="your.email@company.com")
        new_priority = st.selectbox("Priority", ["low", "medium", "high"], index=1)
        new_category = st.selectbox("Category", ["general", "technical", "billing", "feature_request", "bug", "documentation"])
        
        if st.form_submit_button("Create Ticket", use_container_width=True):
            if new_title and new_created_by:
                create_ticket(new_title, new_created_by, new_priority, new_category)
                st.success("✓ Ticket created successfully!")
                st.session_state.view_mode = "list"
                st.rerun()
            else:
                st.error("Please fill in all fields")

# Main content area
if st.session_state.view_mode == "list":
    # List all tickets
    st.header("All Support Tickets")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox("🗒️ Filter by Status", ["All", "open", "in_progress", "resolved", "closed"])
    with col2:
        priority_filter = st.selectbox("🔥 Filter by Priority", ["All", "high", "medium", "low"])
    with col3:
        category_filter = st.selectbox("📋 Filter by Category", ["All", "general", "technical", "billing", "feature_request", "bug", "documentation"])
    
    st.markdown("---")
    
    tickets = get_all_tickets(status_filter, priority_filter, category_filter)
    
    if not tickets:
        st.info("No tickets found. Create one using the sidebar or adjust filters!")
    else:
        st.caption(f"Showing {len(tickets)} ticket(s)")
        st.markdown("")
        # Display tickets in cards
        for ticket in tickets:
            col1, col2, col3, col4 = st.columns([0.5, 2.5, 2, 1])
            
            with col1:
                st.markdown(f"### #{ticket['ticket_id']}")
            
            with col2:
                st.markdown(f"**{ticket['title']}**")
                st.caption(f"Created by {ticket['created_by']}")
            
            with col3:
                status_emoji = get_status_color(ticket['status'])
                priority_emoji = get_priority_emoji(ticket.get('priority', 'medium'))
                category_emoji = get_category_emoji(ticket.get('category', 'general'))
                st.markdown(f"{status_emoji} **{ticket['status'].replace('_', ' ').title()}**")
                st.caption(f"{priority_emoji} {ticket.get('priority', 'medium').title()} | {category_emoji} {ticket.get('category', 'general').replace('_', ' ').title()} | 💬 {ticket['message_count']} msg")
            
            with col4:
                if st.button("View Details", key=f"view_{ticket['ticket_id']}", use_container_width=True):
                    st.session_state.selected_ticket = ticket['ticket_id']
                    st.session_state.view_mode = "detail"
                    st.rerun()
            
            st.markdown("---")

elif st.session_state.view_mode == "detail" and st.session_state.selected_ticket:
    # Show ticket details
    ticket = get_ticket_details(st.session_state.selected_ticket)
    
    if not ticket:
        st.error("Ticket not found!")
        st.session_state.view_mode = "list"
        st.rerun()
    else:
        # Ticket header
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.header(f"🎫 Ticket #{ticket['ticket_id']}: {ticket['title']}")
            priority_emoji = get_priority_emoji(ticket.get('priority', 'medium'))
            category_emoji = get_category_emoji(ticket.get('category', 'general'))
            st.caption(f"Created by {ticket['created_by']} on {ticket['created_at']}")
            st.caption(f"{priority_emoji} Priority: {ticket.get('priority', 'medium').title()} | {category_emoji} Category: {ticket.get('category', 'general').replace('_', ' ').title()}")
        
        with col2:
            status_emoji = get_status_color(ticket['status'])
            st.markdown(f"### {status_emoji} {ticket['status'].replace('_', ' ').title()}")
        
        st.markdown("---")
        
        # Update ticket properties section
        st.subheader("⚙️ Update Ticket Properties")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            new_status = st.selectbox(
                "Status",
                ["open", "in_progress", "resolved", "closed"],
                index=["open", "in_progress", "resolved", "closed"].index(ticket['status'])
            )
            if st.button("Update Status", use_container_width=True):
                update_ticket_status(ticket['ticket_id'], new_status)
                st.success(f"✓ Status updated!")
                st.rerun()
        
        with col2:
            new_priority = st.selectbox(
                "Priority",
                ["low", "medium", "high"],
                index=["low", "medium", "high"].index(ticket.get('priority', 'medium'))
            )
            if st.button("Update Priority", use_container_width=True):
                update_ticket_priority(ticket['ticket_id'], new_priority)
                st.success(f"✓ Priority updated!")
                st.rerun()
        
        with col3:
            new_category = st.selectbox(
                "Category",
                ["general", "technical", "billing", "feature_request", "bug", "documentation"],
                index=["general", "technical", "billing", "feature_request", "bug", "documentation"].index(ticket.get('category', 'general'))
            )
            if st.button("Update Category", use_container_width=True):
                update_ticket_category(ticket['ticket_id'], new_category)
                st.success(f"✓ Category updated!")
                st.rerun()
        
        st.markdown("---")
        
        # Messages section
        st.subheader("💬 Conversation")
        
        messages = get_ticket_messages(ticket['ticket_id'])
        
        if not messages:
            st.info("No messages yet. Be the first to add one!")
        else:
            for msg in messages:
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"**{msg['author']}**")
                    with col2:
                        st.caption(str(msg['created_at']))
                    
                    st.markdown(msg['message_text'])
                    st.markdown("")
        
        st.markdown("---")
        
        # Add new message
        st.subheader("➕ Add Message")
        
        with st.form("add_message_form"):
            message_author = st.text_input("Your Email", placeholder="your.email@company.com")
            message_text = st.text_area("Message", placeholder="Type your message here...", height=100)
            
            if st.form_submit_button("Send Message", use_container_width=True):
                if message_author and message_text:
                    add_message(ticket['ticket_id'], message_text, message_author)
                    st.success("✓ Message added successfully!")
                    st.rerun()
                else:
                    st.error("Please fill in all fields")

elif st.session_state.view_mode == "stats":
    # Statistics dashboard
    st.header("📊 Support Ticket Statistics")
    
    stats = get_ticket_statistics()
    
    # Overview metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Tickets", stats['totals']['total_tickets'])
    
    with col2:
        st.metric("Total Messages", stats['totals']['total_messages'])
    
    with col3:
        st.metric("New This Week", stats['recent_tickets'])
    
    st.markdown("---")
    
    # Charts in columns
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("🗒️ Tickets by Status")
        if stats['status_counts']:
            for item in stats['status_counts']:
                status_emoji = get_status_color(item['status'])
                st.metric(
                    f"{status_emoji} {item['status'].replace('_', ' ').title()}",
                    item['count']
                )
        else:
            st.info("No data available")
    
    with col2:
        st.subheader("🔥 Tickets by Priority")
        if stats['priority_counts']:
            for item in stats['priority_counts']:
                priority_emoji = get_priority_emoji(item['priority'])
                st.metric(
                    f"{priority_emoji} {item['priority'].title()}",
                    item['count']
                )
        else:
            st.info("No data available")
    
    with col3:
        st.subheader("📋 Tickets by Category")
        if stats['category_counts']:
            for item in stats['category_counts']:
                category_emoji = get_category_emoji(item['category'])
                st.metric(
                    f"{category_emoji} {item['category'].replace('_', ' ').title()}",
                    item['count']
                )
        else:
            st.info("No data available")
    
    st.markdown("---")
    st.info("ℹ️ Statistics are updated in real-time based on your ticket data.")

# Footer
st.markdown("---")
st.caption("Powered by Databricks Apps + Lakebase Postgres")
