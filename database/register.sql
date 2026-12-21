-- Oracle / SQL*Plus. Run in a new session connected to your game's schema.
-- Check OBJECT_TEMPLATES and the table owner before running this transaction.
-- Existing exact registrations are accepted. Conflicts abort all six.
whenever oserror exit failure rollback
whenever sqlerror exit failure rollback
set define off
set serveroutput on

declare
  procedure register_template(p_id number, p_name varchar2) is
    total number;
    exact_matches number;
  begin
    select count(*), count(case when id = p_id and name = p_name then 1 end)
      into total, exact_matches
      from object_templates where id = p_id or lower(name) = lower(p_name);
    if total = 0 then
      insert into object_templates (id, name) values (p_id, p_name);
      dbms_output.put_line('Inserted ' || p_name);
    elsif total = 1 and exact_matches = 1 then
      dbms_output.put_line('Already registered ' || p_name);
    else
      raise_application_error(-20001, 'Template ID or path in use for ' || p_name);
    end if;
  end;
begin
  register_template(-533088209, 'object/ship/player/player_razor_crest.iff');
  register_template(-852319160, 'object/ship/player/shared_player_razor_crest.iff');
  register_template(1327015783, 'object/intangible/ship/razor_crest_pcd.iff');
  register_template(-1987024780, 'object/intangible/ship/shared_razor_crest_pcd.iff');
  register_template(-1283150440, 'object/tangible/ship/crafted/chassis/razor_crest_deed.iff');
  register_template(741200070, 'object/tangible/ship/crafted/chassis/shared_razor_crest_deed.iff');
end;
/
commit;
