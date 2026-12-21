-- Read-only. Expect six matching rows. Check every ID and path against register.sql.
select id, name
from object_templates
where id in (-533088209,-852319160,1327015783,-1987024780,-1283150440,741200070)
   or instr(lower(name), 'razor_crest') > 0
order by name;

-- A nonzero result means persisted objects may depend on this port.
select count(*) as crest_references
from objects
where object_template_id in (-533088209,-852319160,1327015783,-1987024780,-1283150440,741200070);
