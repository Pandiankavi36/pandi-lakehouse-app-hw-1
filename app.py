"""
Support Ticket System - Databricks App
A simple support ticket management system backed by Lakebase Postgres.

Features:
- View all support tickets
- Select a ticket and view its messages
- Create new tickets
- Add messages to existing tickets
- Update ticket status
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
    st.session_state.view_mode = "list"  # "list" or "detail"


def get_all_tickets():
    """Retrieve all tickets from the database."""
    return lakebase.run_query(
        """
        SELECT ticket_id, title, status, created_by, created_at,
               (SELECT COUNT(*) FROM ticket_messages WHERE ticket_id = tickets.ticket_id) as message_count
        FROM tickets
        ORDER BY created_at DESC
        """
    )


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
        "SELECT ticket_id, title, status, created_by, created_at FROM tickets WHERE ticket_id = %s",
        (ticket_id,)
    )
    return result[0] if result else None


def create_ticket(title, created_by):
    """Create a new ticket."""
    lakebase.run_write(
        "INSERT INTO tickets (title, status, created_by) VALUES (%s, %s, %s)",
        (title, "open", created_by)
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


def get_status_color(status):
    """Return a color for the given status."""
    colors = {
        "open": "🔴",
        "in_progress": "🟡",
        "resolved": "🟢",
        "closed": "⚫"
    }
    return colors.get(status, "⚪")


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
    
    st.markdown("---")
    st.header("➕ Create New Ticket")
    
    with st.form("new_ticket_form"):
        new_title = st.text_input("Ticket Title", placeholder="Brief description of the issue")
        new_created_by = st.text_input("Your Email", placeholder="your.email@company.com")
        
        if st.form_submit_button("Create Ticket", use_container_width=True):
            if new_title and new_created_by:
                create_ticket(new_title, new_created_by)
                st.success("✓ Ticket created successfully!")
                st.session_state.view_mode = "list"
                st.rerun()
            else:
                st.error("Please fill in all fields")

# Main content area
if st.session_state.view_mode == "list":
    # List all tickets
    st.header("All Support Tickets")
    
    tickets = get_all_tickets()
    
    if not tickets:
        st.info("No tickets found. Create one using the sidebar!")
    else:
        # Display tickets in cards
        for ticket in tickets:
            col1, col2, col3, col4 = st.columns([0.5, 3, 1.5, 1])
            
            with col1:
                st.markdown(f"### #{ticket['ticket_id']}")
            
            with col2:
                st.markdown(f"**{ticket['title']}**")
                st.caption(f"Created by {ticket['created_by']}")
            
            with col3:
                status_emoji = get_status_color(ticket['status'])
                st.markdown(f"{status_emoji} **{ticket['status'].replace('_', ' ').title()}**")
                st.caption(f"💬 {ticket['message_count']} messages")
            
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
            st.caption(f"Created by {ticket['created_by']} on {ticket['created_at']}")
        
        with col2:
            status_emoji = get_status_color(ticket['status'])
            st.markdown(f"### {status_emoji} {ticket['status'].replace('_', ' ').title()}")
        
        st.markdown("---")
        
        # Update status section
        st.subheader("Update Status")
        col1, col2 = st.columns([2, 1])
        
        with col1:
            new_status = st.selectbox(
                "Change ticket status",
                ["open", "in_progress", "resolved", "closed"],
                index=["open", "in_progress", "resolved", "closed"].index(ticket['status'])
            )
        
        with col2:
            if st.button("Update Status", use_container_width=True):
                update_ticket_status(ticket['ticket_id'], new_status)
                st.success(f"✓ Status updated to '{new_status}'")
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

# Footer
st.markdown("---")
st.caption("Powered by Databricks Apps + Lakebase Postgres")
