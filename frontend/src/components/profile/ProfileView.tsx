/**
 * User profile view
 */

import { useAuth } from '../../contexts';
import './ProfileView.css';

export function ProfileView() {
  const { user } = useAuth();

  if (!user) {
    return (
      <div className="profile-view">
        <p>Please log in to view your profile.</p>
      </div>
    );
  }

  return (
    <div className="profile-view">
      <div className="profile-header">
        <div className="profile-avatar">
          {user.first_name[0]}{user.last_name[0]}
        </div>
        <div className="profile-info">
          <h1 className="profile-name">{user.first_name} {user.last_name}</h1>
          <p className="profile-email">{user.email}</p>
        </div>
      </div>

      <div className="profile-section">
        <h2 className="section-title">Personal Information</h2>
        <div className="info-grid">
          <div className="info-item">
            <span className="info-label">First Name</span>
            <span className="info-value">{user.first_name}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Last Name</span>
            <span className="info-value">{user.last_name}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Email</span>
            <span className="info-value">{user.email}</span>
          </div>
          {user.date_of_birth && (
            <div className="info-item">
              <span className="info-label">Date of Birth</span>
              <span className="info-value">{user.date_of_birth}</span>
            </div>
          )}
        </div>
      </div>

      {user.medical_record && (
        <>
          {user.medical_record.conditions && user.medical_record.conditions.length > 0 && (
            <div className="profile-section">
              <h2 className="section-title">Medical Conditions</h2>
              <div className="tag-list">
                {user.medical_record.conditions.map((c, i) => (
                  <span key={i} className="tag">{c.name}</span>
                ))}
              </div>
            </div>
          )}

          {user.medical_record.medications && user.medical_record.medications.length > 0 && (
            <div className="profile-section">
              <h2 className="section-title">Medications</h2>
              <div className="tag-list">
                {user.medical_record.medications.map((m, i) => (
                  <span key={i} className="tag tag-blue">{m.name}</span>
                ))}
              </div>
            </div>
          )}

          {user.medical_record.allergies && user.medical_record.allergies.length > 0 && (
            <div className="profile-section">
              <h2 className="section-title">Allergies</h2>
              <div className="tag-list">
                {user.medical_record.allergies.map((a, i) => (
                  <span key={i} className="tag tag-red">{a.allergen}</span>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
