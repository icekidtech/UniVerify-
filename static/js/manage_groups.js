document.addEventListener('DOMContentLoaded', function() {
  const modal = document.getElementById('group-modal');
  const deleteModal = document.getElementById('delete-modal');
  const addGroupBtn = document.getElementById('add-group-btn');
  const closeBtn = document.querySelector('.close');
  const cancelBtns = document.querySelectorAll('.btn-cancel');
  const groupForm = document.getElementById('group-form');
  const modalTitle = document.getElementById('modal-title');
  const groupsTbody = document.getElementById('groups-tbody');

  let editingGroupId = null;
  let deletingGroupId = null;

  // ===== MODAL CONTROLS =====

  // Open modal for new group
  addGroupBtn.addEventListener('click', function() {
    editingGroupId = null;
    modalTitle.textContent = 'Add New WhatsApp Group';
    groupForm.reset();
    groupForm.action = '/admin/add-group';
    document.querySelector('input[name="gender_restriction"][value="All"]').checked = true; // ✅ Reset gender to All
    resetAccessLevelFields();
    modal.style.display = 'block';
  });

  // Close modal
  closeBtn.addEventListener('click', () => {
    modal.style.display = 'none';
  });

  cancelBtns.forEach(btn => {
    btn.addEventListener('click', function() {
      if (this.closest('#group-modal')) {
        modal.style.display = 'none';
      } else if (this.closest('#delete-modal')) {
        deleteModal.style.display = 'none';
      }
    });
  });

  // Close modal when clicking outside
  window.addEventListener('click', (e) => {
    if (e.target == modal) {
      modal.style.display = 'none';
    }
    if (e.target == deleteModal) {
      deleteModal.style.display = 'none';
    }
  });

  // ===== LOAD GROUPS =====

  function loadGroups() {
    fetch('/admin/groups-list')
      .then(response => response.json())
      .then(data => {
        renderGroupsTable(data.groups);
      })
      .catch(error => {
        console.error('Error loading groups:', error);
        alert('Error loading groups');
      });
  }

  // ===== RENDER TABLE =====

  function renderGroupsTable(groups) {
    groupsTbody.innerHTML = '';

    if (groups.length === 0) {
      groupsTbody.innerHTML = `
        <tr>
          <td colspan="9" style="text-align: center; padding: 40px; color: #999;">
            No groups yet. Create one to get started!
          </td>
        </tr>
      `;
      return;
    }

    groups.forEach(group => {
      const statusBadge = `
        <span class="status-badge status-${group.is_active ? 'active' : 'inactive'}">
          ${group.is_active ? 'Active' : 'Inactive'}
        </span>
      `;

      const accessBadge = `
        <span class="access-level-badge access-${group.access_level}">
          ${group.access_level.toUpperCase()}
        </span>
      `;

      const seriesDeptInfo = group.access_level === 'global'
        ? 'All Series'
        : group.access_level === 'series'
        ? `Series ${group.series_id}`
        : `${group.department}`;

      // IMPROVED: Gender restriction badge with debugging
      const genderValue = (group.gender_restriction || 'All').trim();
      console.log(`Group: ${group.name}, Gender: ${genderValue}`); // Debug log
      
      let genderBadge = '';
      
      switch(genderValue) {
        case 'All':
          genderBadge = '<span style="background: #e7f3ff; color: #004085; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">👥 All</span>';
          break;
        case 'Male':
          genderBadge = '<span style="background: #cfe2ff; color: #084298; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">👨 Male</span>';
          break;
        case 'Female':
          genderBadge = '<span style="background: #f8d7da; color: #842029; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">👩 Female</span>';
          break;
        case 'Male-Female':
          genderBadge = '<span style="background: #fff3cd; color: #664d03; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">👨👩 M&F</span>';
          break;
        case 'Other':
          genderBadge = '<span style="background: #e2e3e5; color: #41464b; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">✨ Other</span>';
          break;
        default:
          genderBadge = `<span style="background: #e7f3ff; color: #004085; padding: 4px 8px; border-radius: 3px; font-size: 11px; font-weight: 600;">👥 ${genderValue}</span>`;
      }

      const createdDate = new Date(group.created_at).toLocaleDateString();

      const row = document.createElement('tr');
      row.innerHTML = `
        <td>${group.id}</td>
        <td><strong>${group.icon_emoji || '📱'} ${group.name}</strong></td>
        <td>${group.description || '-'}</td>
        <td>${accessBadge}</td>
        <td>${seriesDeptInfo}</td>
        <td>${genderBadge}</td>
        <td>${statusBadge}</td>
        <td>${createdDate}</td>
        <td>
          <div class="action-buttons">
            <button class="btn-edit" data-group-id="${group.id}">Edit</button>
            <button class="btn-delete" data-group-id="${group.id}">Delete</button>
          </div>
        </td>
      `;
      groupsTbody.appendChild(row);
    });

    // Attach event listeners to action buttons
    attachActionListeners();
  }

  // ===== ACTION LISTENERS =====

  function attachActionListeners() {
    // Edit buttons
    document.querySelectorAll('.btn-edit').forEach(btn => {
      btn.addEventListener('click', function() {
        const groupId = parseInt(this.dataset.groupId);
        editGroup(groupId);
      });
    });

    // Delete buttons
    document.querySelectorAll('.btn-delete').forEach(btn => {
      btn.addEventListener('click', function() {
        const groupId = parseInt(this.dataset.groupId);
        showDeleteConfirmation(groupId);
      });
    });
  }

  // ===== EDIT GROUP =====

  function editGroup(groupId) {
    fetch(`/admin/get-group/${groupId}`)
      .then(response => response.json())
      .then(group => {
        editingGroupId = groupId;
        modalTitle.textContent = 'Edit WhatsApp Group';

        // Populate form fields
        document.getElementById('group-name').value = group.name;
        document.getElementById('group-link').value = group.original_link;
        document.getElementById('group-description').value = group.description || '';
        document.getElementById('group-emoji').value = group.icon_emoji || '';
        document.getElementById('access-level').value = group.access_level;
        document.getElementById('group-series').value = group.series_id || '';
        document.getElementById('group-department').value = group.department || '';
        document.getElementById('group-status').value = group.is_active ? 'true' : 'false';
        
        // NEW: Set gender restriction radio button
        const genderValue = group.gender_restriction || 'All';
        document.querySelector(`input[name="gender_restriction"][value="${genderValue}"]`).checked = true;

        // Update form action
        groupForm.action = `/admin/update-group/${groupId}`;

        // Update access level fields visibility
        updateAccessLevelFields();

        // Show modal
        modal.style.display = 'block';
      })
      .catch(error => {
        console.error('Error fetching group:', error);
        alert('Error loading group details');
      });
  }

  // ===== DELETE CONFIRMATION =====

  function showDeleteConfirmation(groupId) {
    deletingGroupId = groupId;
    deleteModal.style.display = 'block';
  }

  document.getElementById('confirm-delete-btn').addEventListener('click', function() {
    if (deletingGroupId) {
      deleteGroup(deletingGroupId);
    }
  });

  function deleteGroup(groupId) {
    const form = document.createElement('form');
    form.method = 'POST';
    form.action = `/admin/delete-group/${groupId}`;
    document.body.appendChild(form);
    form.submit();
  }

  // ===== FORM SUBMISSION =====

  groupForm.addEventListener('submit', function(e) {
    e.preventDefault();

    // Client-side validation
    const accessLevel = document.getElementById('access-level').value;
    if (!accessLevel) {
      alert('Please select an access level');
      return;
    }

    if (accessLevel === 'series' && !document.getElementById('group-series').value) {
      alert('Please select a series');
      return;
    }

    if (accessLevel === 'department') {
      if (!document.getElementById('group-series').value) {
        alert('Please select a series');
        return;
      }
      if (!document.getElementById('group-department').value) {
        alert('Please select a department');
        return;
      }
    }

    // Submit form
    this.submit();
  });

  // ===== ACCESS LEVEL FIELD VISIBILITY =====

  window.updateAccessLevelFields = function() {
    const accessLevel = document.getElementById('access-level').value;
    const seriesGroup = document.getElementById('series-group');
    const departmentGroup = document.getElementById('department-group');

    // Hide all first
    seriesGroup.style.display = 'none';
    departmentGroup.style.display = 'none';

    // Show based on selection
    if (accessLevel === 'series') {
      seriesGroup.style.display = 'block';
      document.getElementById('group-series').required = true;
    } else if (accessLevel === 'department') {
      seriesGroup.style.display = 'block';
      departmentGroup.style.display = 'block';
      document.getElementById('group-series').required = true;
      document.getElementById('group-department').required = true;
    }
  };

  function resetAccessLevelFields() {
    document.getElementById('access-level').value = '';
    document.getElementById('group-series').value = '';
    document.getElementById('group-department').value = '';
    document.getElementById('series-group').style.display = 'none';
    document.getElementById('department-group').style.display = 'none';
  }

  // ===== INITIAL LOAD =====

  loadGroups();
});