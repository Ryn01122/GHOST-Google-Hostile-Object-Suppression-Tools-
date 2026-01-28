try:
    from .auth import Auth
    from .config import Config
except ImportError:
    from auth import Auth
    from config import Config
import logging

class Blocker:
    def __init__(self, auth_instance: Auth, config_instance: Config):
        self.auth = auth_instance
        self.config = config_instance
        # We need the user email to be the subject for delegation.
        # Assuming admin email is in config or we use a default.
        self.subject = self.config.get('admin_email') or 'admin@example.com' # Fallback
        self.policy_service = None
        self.directory_service = None

    def _get_policy_service(self):
        if not self.policy_service:
            self.policy_service = self.auth.get_service('chromepolicy', 'v1', subject=self.subject)
        return self.policy_service

    def _get_directory_service(self):
        if not self.directory_service:
            self.directory_service = self.auth.get_service('admin', 'directory_v1', subject=self.subject)
        return self.directory_service
        
    def resolve_ous(self):
        """
        Returns the OU mapping from config.
        """
        if hasattr(self.config, 'config'):
             return self.config.config.get('ou_mappings', {})
        return self.config.get('ou_mappings') or {}

    def block_url(self, patterns_to_block, target_ou_ids):
        """
        Adds the list of patterns to the urlBlocklist policy for the specified OU IDs.
        Args:
            patterns_to_block (list): List of URL strings or wildcards to block.
            target_ou_ids (list): List of OU IDs to apply the block to.
        """
        if isinstance(patterns_to_block, str):
            patterns_to_block = [patterns_to_block]
            
        service = self._get_policy_service()
        
        for ou_id in target_ou_ids:
            policy_target_key = {
                "targetResource": f"orgunits/{ou_id}"
            }
            
            # 1. Resolve Policy
            request_body = {
                "policySchemaFilter": "chrome.users.UrlBlocking",
                "policyTargetKey": policy_target_key
            }
            
            # Using 'resolve' to get current effective policy
            current_blacklist = []
            try:
                customer_str = f"customers/{self.config.get('customer_id')}"
                resolved = service.customers().policies().resolve(
                    customer=customer_str,
                    body=request_body
                ).execute()
                
                if 'resolvedPolicies' in resolved:
                    for p in resolved['resolvedPolicies']:
                        # The policySchema is inside the 'value' dict
                        policy_value_wrapper = p.get('value', {})
                        if policy_value_wrapper.get('policySchema') == 'chrome.users.UrlBlocking':
                            # The actual list is inside 'value' -> 'value'
                            val = policy_value_wrapper.get('value', {})
                            current_blacklist = val.get('urlBlocklist') or val.get('URLBlocklist') or []
            except Exception as e:
                error_str = str(e)
                if "404" in error_str:
                    logging.warning(f"Resolve returned 404 for {ou_id}, assuming empty blacklist.")
                else:
                    logging.error(f"Resolution failed: {e}")
                    raise e
            
            # Identify new items to add
            items_to_add = []
            for pattern in patterns_to_block:
                if pattern not in current_blacklist:
                    items_to_add.append(pattern)
            
            if items_to_add:
                # Check Limit
                if len(current_blacklist) + len(items_to_add) > 1000:
                    logging.error(f"QUOTA ERROR: OU {ou_id} blocklist is full ({len(current_blacklist)}/1000). Cannot add {len(items_to_add)} new items.")
                    # We can raise an error or just skip this OU
                    raise Exception(f"Blocklist full for OU {ou_id}. Please remove items in Admin Console.")

                current_blacklist.extend(items_to_add)
                
                # 2. Modify Policy
                modify_body = {
                    "requests": [
                        {
                            "policyTargetKey": policy_target_key,
                            "policyValue": {
                                "policySchema": "chrome.users.UrlBlocking",
                                "value": {
                                    "urlBlocklist": current_blacklist
                                }
                            },
                            "updateMask": "urlBlocklist"
                        }
                    ]
                }
                
                service.customers().policies().orgunits().batchModify(
                    customer=customer_str,
                    body=modify_body
                ).execute()
        
        return True
