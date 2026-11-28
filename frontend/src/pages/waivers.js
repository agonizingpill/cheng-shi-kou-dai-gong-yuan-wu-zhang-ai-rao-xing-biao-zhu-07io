        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "免扣核准额度",
  "module": "免扣核准",
  "caption": "免扣核准额度",
  "detail": "复核员给偏好卡批出可免的核准项和额度。提报时只免入口命中的核准项，按免掉的权重扣额度。",
  "path": "/waivers",
  "columns": [
    {
      "name": "code",
      "label": "核准编号"
    },
    {
      "name": "profile",
      "label": "偏好卡"
    },
    {
      "name": "approved",
      "label": "核准项"
    },
    {
      "name": "quota",
      "label": "额度上限"
    },
    {
      "name": "used",
      "label": "已用额度"
    },
    {
      "name": "state",
      "label": "状态"
    }
  ],
  "layout": "stack",
  "view": "table",
  "actions": [
    {
      "name": "grant_waiver",
      "label": "批出免扣核准",
      "path": "/waivers/grant",
      "fields": [
        {
          "name": "code",
          "label": "核准编号",
          "kind": "text",
          "initial": "WG-11"
        },
        {
          "name": "profile",
          "label": "偏好卡号",
          "kind": "text",
          "initial": "PR-11"
        },
        {
          "name": "approved",
          "label": "核准项",
          "kind": "json",
          "initial": [
            "石阶",
            "碎石"
          ]
        },
        {
          "name": "limit",
          "label": "额度上限",
          "kind": "float",
          "initial": 3
        }
      ],
      "help": "核准项须是偏好卡里的应规避标记，额度按免掉的权重累计。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "revoke_waiver",
      "label": "撤销免扣核准",
      "path": "/waivers/revoke",
      "fields": [
        {
          "name": "quota",
          "label": "核准编号",
          "kind": "text",
          "initial": "WG-11"
        }
      ],
      "help": "仍有额度占用时须先撤单，撤销后不再参与提报。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "waivers";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
