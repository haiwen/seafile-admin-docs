# Roles and Permissions Support

Seafile provides two built-in user roles: `default` and `guest`. You can change these roles or define new ones in `ENABLED_ROLE_PERMISSIONS` in `seahub_settings.py`. To assign a role, use the user list in the system admin panel. See [Administrator Roles and Permissions](admin_roles_permissions.md) for administrator roles.

## User role permissions

The **Default** column shows the built-in values before any overrides in `seahub_settings.py`.

| Permission | Description | Default | Note |
| --- | --- | --- | --- |
| `can_add_repo` | Create libraries. | `default`: `True`; `guest`: `False` | Creating or sharing a library as public is controlled separately. |
| `can_share_repo` | Share libraries and folders directly with users or groups. | `default`: `True`; `guest`: `False` | Share links and upload links have separate permissions. |
| `can_add_group` | Create groups. | `default`: `True`; `guest`: `False` | — |
| `can_view_org` | View libraries shared with all users in the organization. | `default`: `True`; `guest`: `False` | In multi-tenancy mode, organization membership determines access to this view. In cloud mode without multi-tenancy, the view is disabled. |
| `can_add_public_repo` | Create public libraries or share existing libraries with all signed-in users. | Both: `False` | Outside cloud mode, system administrators can do this regardless of the role setting. In cloud mode, the role setting is ignored: the permission is enabled with multi-tenancy and disabled without it. |
| `can_use_global_address_book` | Search the global address book for users and groups. | `default`: `True`; `guest`: `False` | Users can still search their contacts when this is `False`. In cloud mode, global user search is limited to the organization in an organization context; elsewhere it requires `ENABLE_GLOBAL_ADDRESSBOOK`. |
| `can_generate_share_link` | Create links that let recipients access files or folders. | `default`: `True`; `guest`: `False` | What recipients can do depends on the link's permissions. |
| `can_generate_upload_link` | Create links that let recipients upload files to a folder. | `default`: `True`; `guest`: `False` | — |
| `can_send_share_link_mail` | Send share links by email from Seahub. | `default`: `True`; `guest`: `False` | Requires [email configuration](sending_email.md). |
| `can_invite_guest` | Invite people by email to create guest accounts. | Both: `False` | Requires `ENABLE_GUEST_INVITATION = True`. See [More about guest invitation feature](#more-about-guest-invitation-feature). |
| `can_drag_drop_folder_to_sync` | Start syncing a local folder by dragging it into the desktop sync client. | `default`: `True`; `guest`: `False` | Applies to the drag-and-drop workflow. |
| `can_connect_with_android_clients` | Sign in from the Seafile Android app. | `default`: `True`; `guest`: `False` | — |
| `can_connect_with_ios_clients` | Sign in from the Seafile iOS app. | `default`: `True`; `guest`: `False` | — |
| `can_connect_with_desktop_clients` | Sign in from a Seafile desktop client. | `default`: `True`; `guest`: `False` | — |
| `can_export_files_via_mobile_client` | Export files from a Seafile mobile app. | `default`: `True`; `guest`: `False` | Mobile sign-in is controlled separately for Android and iOS. |
| `storage_ids` | Specify which storage backends users with the role can select when creating a library. | Both: `[]` | Applies when `STORAGE_CLASS_MAPPING_POLICY = 'ROLE_BASED'`. See [Multiple storage backends](../setup/setup_with_multiple_storage_backends.md). |
| `role_quota` | Set a storage quota for users with the role, for example `'100G'`. | Both: `''` | An empty string sets no role quota override. A configured quota is applied when a user with the role signs in. |
| `can_create_wiki` | Create wikis. | `default`: `True`; `guest`: `False` | Requires `ENABLE_WIKI = True`. |
| `can_publish_wiki` | Publish a wiki at a URL that anonymous visitors can access. | `default`: `True`; `guest`: `False` | Requires `ENABLE_WIKI = True`. |
| `upload_rate_limit` | Set the role's upload speed limit in KB/s (1 KB = 1,000 bytes). | Both: `0` | `0` sets no role speed limit. See [Applying transfer speed limits](#applying-transfer-speed-limits). |
| `download_rate_limit` | Set the role's download speed limit in KB/s (1 KB = 1,000 bytes). | Both: `0` | `0` sets no role speed limit. See [Applying transfer speed limits](#applying-transfer-speed-limits). |
| `monthly_download_traffic_limit` | Set the monthly download allowance for a user outside an organization. | Both: `''` | See [Monthly traffic limits](#monthly-traffic-limits). |
| `monthly_download_traffic_limit_per_user` | Set the monthly download allowance per member-quota unit for an organization with the role. | Both: `''` | A download allowance set directly for the organization takes precedence. See [Monthly traffic limits](#monthly-traffic-limits). |
| `monthly_upload_traffic_limit` | Set the monthly upload allowance for a user outside an organization. | Both: `''` | See [Monthly traffic limits](#monthly-traffic-limits). |
| `monthly_upload_traffic_limit_per_user` | Set the monthly upload allowance per member-quota unit for an organization with the role. | Both: `''` | See [Monthly traffic limits](#monthly-traffic-limits). |
| `can_choose_office_suite` | Choose which configured online Office suite an eligible library uses. | `default`: `True`; `guest`: `False` | Pro only. Applies to the library's suite selector when multiple-office-suite support is enabled. See [Office suite selection](#office-suite-selection). |
| `monthly_ai_credit_per_user` | Set the monthly Seafile AI credit allowance. | `default`: `-1`; `guest`: Not set | `-1` means unlimited. For an organization, the shared allowance is the role value multiplied by its member quota. See [AI usage statistics](../extension/seafile-ai.md#enable-ai-usage-statistics). |
| `can_use_sso_in_multi_tenancy` | Allow an organization with the role to use its own ADFS/SAML single sign-on. | `default`: `True`; `guest`: `False` | Uses the organization's role and requires `ENABLE_MULTI_ADFS = True`. See [Multi-tenancy](multi_tenancy.md). |

### Office suite selection

When Seafile Pro is configured with multiple online Office suites (for example, OnlyOffice and Collabora Online) and `ENABLE_MULTIPLE_OFFICE_SUITE = True`, this permission controls whether users can change the library's suite under **Advanced > Office Suite**. Department libraries do not have a per-library suite selector. A deployment with a single editor and multiple-suite support disabled does not use this permission.

Setting `can_choose_office_suite` to `False` hides the selector without disabling online viewing or editing. When a user clicks a supported Office document, it still opens in the suite selected for the library. If none was selected, Seafile uses the default for the library owner's role, if configured, or the server-wide default suite. The file's access permissions and the editor's configuration determine whether the user can edit it or only view it. If no online preview is available for that Office format, the user sees the usual file preview page with an unsupported-preview message and can download the file if permitted.

The setting chooses a suite for the library, rather than granting access to specific file types. Supported Office documents are routed according to the configured file types (`OFFICE_SUITE_ENABLED_FILE_TYPES` in multiple-suite mode). Clicking a PDF opens Seafile's built-in PDF viewer regardless of this permission. The viewer offers an **Edit** action when OnlyOffice is the applicable suite, PDF editing is configured, and the file's permissions and lock state allow editing.

### Applying transfer speed limits

After changing `upload_rate_limit` or `download_rate_limit`, run the following command from the `seafile-server-latest` directory to apply the settings:

```sh
./seahub.sh python-env python3 seahub/manage.py set_user_role_upload_download_rate_limit
```

### Monthly traffic limits

Monthly allowances measure bytes transferred in a calendar month. Use quota strings such as `'500M'` or `'100G'`; `''` means there is no monthly limit set by the role. For organization traffic, the shared allowance is the value of the corresponding `*_per_user` setting multiplied by the organization's member quota.

Seafile counts web, share-link, and synchronization transfers. Uploads and downloads are counted and throttled independently. When one allowance is exceeded, Seafile reduces the corresponding speed to `UPLOAD_LIMIT_WHEN_THROTTLE` or `DOWNLOAD_LIMIT_WHEN_THROTTLE` (both default to `'1k'`, or 1 KB/s).

## Edit built-in roles

Specify only the settings you want to override. For example, the following configuration lets `default` users invite guests and, outside cloud and multi-tenancy modes, lets `guest` users see libraries shared with the organization. The transfer limits shown are example overrides.

```py
ENABLED_ROLE_PERMISSIONS = {
    'default': {
        'can_invite_guest': True,
        'upload_rate_limit': 2000,  # KB/s
        'download_rate_limit': 4000,
        'monthly_download_traffic_limit': '100G',
        'monthly_download_traffic_limit_per_user': '100G',
        'monthly_upload_traffic_limit': '50G',
        'monthly_upload_traffic_limit_per_user': '50G',
    },
    'guest': {
        'can_view_org': True,
        'upload_rate_limit': 100,
        'download_rate_limit': 200,
        'monthly_download_traffic_limit': '10G',
        'monthly_download_traffic_limit_per_user': '10G',
        'monthly_upload_traffic_limit': '5G',
        'monthly_upload_traffic_limit_per_user': '5G',
    },
}
```

### More about guest invitation feature

An user who has `can_invite_guest` permission can invite people outside of the organization as guest.

In order to use this feature, in addition to granting `can_invite_guest` permission to the user, add the  following line to `seahub_settings.py`,

```
ENABLE_GUEST_INVITATION = True

# invitation expire time
INVITATIONS_TOKEN_AGE = 72 # hours
```

After restarting, users who have `can_invite_guest` permission will see "Invite People" section at sidebar of home page.

Users can invite a guest user by providing his/her email address, system will email the invite link to the user.

!!! tip

    If you want to block certain email addresses for the invitation, you can define a blacklist, e.g.

    ```
    INVITATION_ACCEPTER_BLACKLIST = ["a@a.com", "*@a-a-a.com", r".*@(foo|bar).com", ]
    ```

    After that, email address "a@a.com", any email address ends with "@a-a-a.com" and any email address ends with "@foo.com" or "@bar.com" will not be allowed.


## Add custom roles

A custom role starts with Seahub's built-in `default` values, before any overrides you make to the `default` role. For example, add an `employee` entry to `ENABLED_ROLE_PERMISSIONS` in `seahub_settings.py` to allow employees to invite guests and create public libraries, subject to the requirements in the table above. If you already have an `ENABLED_ROLE_PERMISSIONS` dictionary, add the new role to that dictionary:

```py
ENABLED_ROLE_PERMISSIONS = {
    'employee': {
        'can_add_public_repo': True,
        'can_invite_guest': True,
    },
}
```
