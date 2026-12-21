package script.old_flurry;

import script.library.space_crafting;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;

public class razor_crest_deed extends script.base_script {
    private static final String LOCK = "chassis_deed.inUse";
    private static final String PCD = "object/intangible/ship/razor_crest_pcd.iff";
    private static final string_id MENU = new string_id("sui", "create_vehicle");

    public int OnGetAttributes(obj_id self, obj_id player, String[] names, String[] attribs) throws InterruptedException {
        int n = utils.getValidAttributeIndex(names);
        if (n >= 0 && n + 2 < names.length && n + 2 < attribs.length) {
            names[n] = "pilotSkillRequired";
            attribs[n++] = "@space_crafting_n:all_master";
            names[n] = "chassisHitpoints";
            attribs[n++] = "10000/10000";
            names[n] = "chassisMass";
            attribs[n] = "5255250";
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException {
        if (utils.isNestedWithin(self, player) && !hasObjVar(self, "old_flurry.crest.reviewDevice") && !utils.hasScriptVar(self, LOCK))
            menu.addRootMenu(menu_info_types.SERVER_MENU1, MENU);
        return SCRIPT_CONTINUE;
    }

    private static boolean seen(obj_id[] before, obj_id item) {
        if (before != null)
            for (obj_id old : before) if (item.equals(old)) return true;
        return false;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException {
        if (item != menu_info_types.SERVER_MENU1 || !exists(self) || !utils.isNestedWithin(self, player)
                || hasObjVar(self, "old_flurry.crest.reviewDevice") || utils.hasScriptVar(self, LOCK)) return SCRIPT_CONTINUE;
        obj_id datapad = utils.getDatapad(player);
        if (!isIdValid(datapad) || !exists(datapad) || getVolumeFree(datapad) < 1) {
            sendSystemMessageTestingOnly(player, "Make room in your datapad and try the Razor Crest Deed again.");
            return SCRIPT_CONTINUE;
        }
        if (hasScript(self, "item.special.nodestroy")) return SCRIPT_CONTINUE;
        obj_id[] before = getContents(datapad);
        utils.setScriptVar(self, LOCK, 1);
        // The chassis helper can return null on success. It owns the certification check,
        // delivery and deed consumption. Never repeat it based on the return value.
        space_crafting.createChassisFromDeed(player, self, 10000f, 10000f, 5255250f, "razor_crest");
        if (!exists(self)) return SCRIPT_CONTINUE;
        obj_id[] after = getContents(datapad);
        if (after != null) {
            for (obj_id device : after) {
                if (!isIdValid(device) || !exists(device) || seen(before, device)
                        || !PCD.equals(getTemplateName(device))) continue;
                // Keep ambiguous results locked for review. Never discard a player's device.
                setObjVar(self, "old_flurry.crest.reviewDevice", device);
                sendSystemMessageTestingOnly(player, "A new Razor Crest device needs a GM check. Please keep the deed.");
                return SCRIPT_CONTINUE;
            }
        }
        utils.removeScriptVar(self, LOCK);
        return SCRIPT_CONTINUE;
    }
}
