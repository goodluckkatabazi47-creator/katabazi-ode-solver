-- Apply as postgres (or a role authorized to alter postgres defaults).
-- Repeat for any other role that creates application functions.
-- Do not grant service_role by default; grant it explicitly per RPC.
-- This does not change existing function grants.
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, anon, authenticated;
