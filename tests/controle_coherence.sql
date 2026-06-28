-- ============================================================
-- SCRIPT CONTRÔLE COHÉRENCE E2E — SAFEMATCH
-- À lancer chaque matin pour le suivi quotidien
-- ============================================================

-- 1. VUE D'ENSEMBLE GLOBALE
SELECT '=== VUE GLOBALE ===' as section;
SELECT
  (SELECT count(*) FROM users) as total_users,
  (SELECT count(*) FROM users WHERE first_name IS NOT NULL AND orientation IS NOT NULL AND gender IS NOT NULL) as profils_complets,
  (SELECT count(*) FROM users WHERE max_distance_km_preference IS NOT NULL) as preferences_completes,
  (SELECT count(*) FROM questionnaires WHERE completed_at IS NOT NULL) as questionnaires_completes,
  (SELECT count(*) FROM questionnaires WHERE completed_at IS NULL) as questionnaires_incomplets,
  (SELECT count(*) FROM invitations) as total_invitations,
  (SELECT count(*) FROM invitations WHERE status = 'ACCEPTED') as invitations_acceptees,
  (SELECT count(*) FROM invitations WHERE status = 'DECLINED') as invitations_refusees,
  (SELECT count(*) FROM matches) as total_matches,
  (SELECT count(*) FROM matches WHERE status = 'ACTIVE') as matches_actifs,
  (SELECT count(*) FROM invitations WHERE first_message_sent_at IS NOT NULL) as messages_envoyes;

-- 2. E02/E03 — PROFIL VRAI USER FIREBASE
SELECT '=== E02/E03 PROFIL VRAI USER FIREBASE ===' as section;
SELECT
  id,
  firebase_uid,
  first_name,
  date_of_birth,
  gender,
  orientation,
  bio,
  relation_type,
  max_distance_km_preference,
  min_age_preference,
  max_age_preference,
  preferred_genders,
  geolocation_enabled
FROM users
WHERE firebase_uid NOT LIKE 'mock%'
ORDER BY id;

-- 3. CONTRÔLE QUESTIONNAIRES — doublons et vecteurs
SELECT '=== CONTRÔLE QUESTIONNAIRES ===' as section;

-- Users avec plusieurs questionnaires complétés (doublons potentiels)
SELECT 'Doublons questionnaires' as check, user_id, count(*) as nb
FROM questionnaires
WHERE completed_at IS NOT NULL
GROUP BY user_id
HAVING count(*) > 1
ORDER BY nb DESC;

-- Questionnaires complétés sans vecteur généré (anomalie)
SELECT 'Questionnaires sans vecteur' as check, q.id, q.user_id, u.first_name, q.completed_at
FROM questionnaires q
JOIN users u ON q.user_id = u.id
LEFT JOIN user_vectors uv ON uv.user_id = q.user_id
WHERE q.completed_at IS NOT NULL
AND uv.id IS NULL;

-- 4. CONTRÔLE INVITATIONS/MATCHS — cohérence statuts
SELECT '=== CONTRÔLE INVITATIONS/MATCHS ===' as section;

-- Self-match (anomalie critique)
SELECT 'Self-match détecté' as check, id, user_id, candidate_user_id
FROM invitations
WHERE user_id = candidate_user_id;

-- Matchs sans invitation associée (anomalie)
SELECT 'Matchs sans invitation' as check, m.id, m.status
FROM matches m
LEFT JOIN invitations i ON m.invitation_id = i.id
WHERE i.id IS NULL;

-- Matchs ACTIVE sans first_message (cohérence)
SELECT 'Matchs ACTIVE sans message' as check, m.id, m.status, m.activated_at, i.first_message_sent_at
FROM matches m
LEFT JOIN invitations i ON m.invitation_id = i.id
WHERE m.status = 'ACTIVE'
AND i.first_message_sent_at IS NULL;

-- 5. CONTRÔLE CHAT/MESSAGES
SELECT '=== CONTRÔLE CHAT/MESSAGES ===' as section;

-- Messages avec match existant et sender valide
SELECT 'Messages avec détail' as check,
  i.id as invitation_id,
  i.user_id as sender_id,
  u.first_name as sender_name,
  u.firebase_uid,
  i.first_message_sent_at,
  m.id as match_id,
  m.status as match_status
FROM invitations i
JOIN users u ON i.user_id = u.id
LEFT JOIN matches m ON m.invitation_id = i.id
WHERE i.first_message_sent_at IS NOT NULL
ORDER BY i.first_message_sent_at DESC;

-- 6. ANOMALIES DÉTECTÉES
SELECT '=== ANOMALIES ===' as section;

-- Users sans firebase_uid (anomalie)
SELECT 'Users sans firebase_uid' as check, id, first_name
FROM users WHERE firebase_uid IS NULL;

-- Invitations expirées encore PENDING (anomalie scheduler)
SELECT 'Invitations PENDING expirées' as check, id, expires_at, status
FROM invitations
WHERE status = 'PENDING'
AND expires_at < NOW();

-- Matches PENDING depuis plus de 24h (anomalie scheduler)
SELECT 'Matches PENDING trop longs' as check, id, created_at, expires_at, status
FROM matches
WHERE status = 'PENDING'
AND created_at < NOW() - INTERVAL '24 hours';

-- 7. SCORES DES MATCHS CRÉÉS
SELECT '=== SCORES DES MATCHS ===' as section;
SELECT
  m.id as match_id,
  m.status,
  u1.first_name as user1,
  u2.first_name as user2,
  uv1.vector as vecteur_user1,
  uv2.vector as vecteur_user2
FROM matches m
JOIN users u1 ON m.participant_low_id = u1.id
JOIN users u2 ON m.participant_high_id = u2.id
LEFT JOIN user_vectors uv1 ON uv1.user_id = u1.id AND uv1.relation_type = 'serious'
LEFT JOIN user_vectors uv2 ON uv2.user_id = u2.id AND uv2.relation_type = 'serious'
ORDER BY m.id;

-- 8. DIMENSIONS VECTEURS PEU DISCRIMINANTES
SELECT '=== VECTEURS PLATS ===' as section;
SELECT
  u.first_name,
  uv.vector,
  uv.relation_type
FROM user_vectors uv
JOIN users u ON uv.user_id = u.id
WHERE uv.vector = '[3,3,3,3,3,3,3]'
   OR uv.vector IN (
     SELECT vector FROM user_vectors
     GROUP BY vector HAVING count(*) > 1
   )
ORDER BY uv.vector;

-- 9. USERS SANS INVITATION MAIS AVEC VECTEUR
SELECT '=== USERS SANS PROPOSITION ===' as section;
SELECT
  u.first_name,
  uv.vector,
  uv.relation_type
FROM user_vectors uv
JOIN users u ON uv.user_id = u.id
WHERE u.id NOT IN (
  SELECT DISTINCT candidate_user_id FROM invitations
)
ORDER BY u.first_name;