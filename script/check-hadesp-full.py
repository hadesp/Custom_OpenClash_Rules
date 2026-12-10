"""Public-template regression checks; no router configuration or subscriptions."""
from pathlib import Path
from ipaddress import ip_address, ip_network
import re
root = Path(__file__).resolve().parent.parent
ini = root.joinpath('cfg/Custom_Clash_Full.ini').read_text(encoding='utf-8')
base_urls = re.findall(r'^clash_rule_base=(.+)$', ini, re.M)
assert len(base_urls) == 1
assert re.fullmatch(r'https://raw\.githubusercontent\.com/hadesp/Custom_OpenClash_Rules/[0-9a-f]{40}/cfg/base/OpenClash_Client_DNS\.yaml', base_urls[0])
base = root.joinpath('cfg/base/OpenClash_Client_DNS.yaml').read_text(encoding='utf-8')
assert not re.search(r'^dns\s*:', base, re.M), 'The cloud template must leave DNS configuration to OpenClash'
rules = re.findall(r'^ruleset=(.+)$', ini, re.M)
groups = re.findall(r'^custom_proxy_group=(.+)$', ini, re.M)
assert len(rules) == 70, len(rules)
mrs_base = 'https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/'
mrs_rules = [rule for rule in rules if '.mrs' in rule]
assert len(mrs_rules) == 41
assert all(re.fullmatch(r'[^,]+,clash-domain:' + re.escape(mrs_base) + r'[a-z0-9@!-]+\.mrs,86400', rule)
           for rule in mrs_rules)
assert not any(',[]GEOSITE,' in rule for rule in rules)
geoip_rules = [rule.split(',[]GEOIP,', 1)[1] for rule in rules if ',[]GEOIP,' in rule]
assert sorted(geoip_rules) == ['cn,no-resolve', 'google,no-resolve', 'netflix,no-resolve', 'private,no-resolve']
assert len(groups) == 62, len(groups)
names = [g.split('`')[0] for g in groups]
assert len(set(names)) == 62
divider = chr(96)
ai_regions = ['🇯🇵 日本节点', '🇸🇬 新加坡节点', '🇺🇸 美国节点', '🌐 其他地区']
ai_nodes = ['🇯🇵 AI日本', '🇹🇼 AI台湾', '🇸🇬 AI新加坡', '🇺🇸 AI美国', '🇭🇰 AI香港']
yaml_ai_choices = [*ai_nodes, '🌐 AI其他手动', '🎯 全球直连']
ai_choices = [*yaml_ai_choices[:-1], '💎 高质量节点', yaml_ai_choices[-1]]
group_specs = {parts[0]: parts[1:] for group in groups if (parts := group.split(divider))}
for service in ('ChatGPT', 'Gemini', 'Claude', 'Copilot', 'Grok', '国外AI服务'):
    assert group_specs['🤖 ' + service] == ['select', *['[]' + name for name in ai_choices]]
for service in ('🇬 谷歌服务', '📢 谷歌FCM'):
    assert group_specs[service] == ['select', *['[]' + name for name in ai_choices]]
for name in ai_nodes:
    assert group_specs[name][0] == 'fallback'
    assert group_specs[name][-2:] == ['https://gemini.google.com/', '300']
    re.compile(group_specs[name][1])
assert '🎛️ AI 手动选择' not in ini
low_pool = re.compile(group_specs['🐢 低倍率节点'][1])
assert all(low_pool.search(name) for name in ('JP 0.01x', '美国 x0.1', '倍率：0.05', '港 ×.1', '下载', '大流量', '省流', '特惠', '福利'))
assert all(not low_pool.search(name) for name in ('美国 x1.01', 'JP v0.1', '美国 IPv6'))
premium_type, premium_filter = group_specs['💎 高质量节点']
assert premium_type == 'select'
premium_pool = re.compile(premium_filter)
assert all(premium_pool.search(label) for label in ('家宽', '商宽', 'residential', 'ISP', 'IEPL02', 'IPLC', 'IPEL', 'ipee', '专线'))
assert not any(premium_pool.search(label) for label in ('SHIPELITE', '高速03|BGP|CMCU', '精品', '原生'))
region_filters = {
    parts[0]: re.compile(parts[2])
    for group in groups
    if (parts := group.split(divider))[1] == 'url-test'
    and parts[0] not in {'♻️ 自动选择', '🐢 低倍率节点', '🔥 高倍率节点', '💎 高质量节点'}
}
for name in ('香港-日本 1x', '台北-美国 1x', '台北 新加坡 1x', '香港 荷兰 1x'):
    assert all(not region_filters[group].search(name) for group in ai_regions), name
region_cases = {
    '🇯🇵 日本节点': ['[订阅 1] 日01', '东京 日常 IPv6', 'JP-02', 'NRT'],
    '🇺🇸 美国节点': ['美国 日常 1x', '纽约 平台', '美西01', 'US01', 'SEA01'],
    '🇭🇰 香港节点': ['香港 日常', '港01', 'HK-01', 'HKG'],
    '🇸🇬 新加坡节点': ['新加坡 平台', '坡02', 'SG02', 'SIN'],
    '🇼🇸 台湾节点': ['台北 日常', '台01', '台家宽', 'TW01', 'TPE'],
    '🌐 其他地区': [
        '日常优化', '美容平台', '葡萄牙 里斯本港', '印尼 雅加达', '马来西亚 坡道',
        '越南 台式', '白俄罗斯', 'North Korea', 'South America', 'LAUSANNE', 'Chisinau SINCE',
        'ROMANIA', 'Christmas Island CHRISTMAS', 'AUSTRALIAN', '荷兰', 'NL01', '土耳其', 'IST',
        '韩国 日常', '韩03', 'KR03', 'ICN', '加拿大 日常', 'CA01', 'YYZ',
        '英国 日常', 'UK02', 'MAN', '法国 日常', 'FR01', 'MRS',
        '德国 日常', 'DE01', 'MUC', '俄罗斯 日常', '俄01', 'RU01', '伦敦 家宽',
    ],
}
assert region_filters.keys() == region_cases.keys()
for region, labels in region_cases.items():
    for label in labels:
        matches = [name for name, pattern in region_filters.items() if pattern.search(label)]
        assert matches == [region], (label, matches, region)
assert '🔒 DoH 代理' not in ini
assert 'Private_Direct.yaml' not in ini
assert rules[:2] == [
    f'🎯 全球直连,clash-domain:{mrs_base}private.mrs,86400',
    '🎯 全球直连,[]GEOIP,private,no-resolve',
]
bing_search_hosts = ('cn.bing.com', 'www.bing.com')
assert rules[2:4] == [f'Ⓜ️ 微软服务,[]DOMAIN,{host}' for host in bing_search_hosts]
assert any(r.startswith('🤖 Copilot,clash-domain:') and r.endswith('/bing.yaml,28800') for r in rules[4:])
for group in groups:
    name, kind, *choices = group.split('`')
    if kind == 'select':
        assert len(choices) == len(set(choices)), (name, 'duplicate choices')
        if name == '🚀 手动选择':
            assert choices[-1] == '.*' and choices.count('.*') == 1
        else:
            assert '.*' not in choices, name
    for choice in choices:
        if choice.startswith('[]') and choice[2:] not in ['DIRECT', 'REJECT']:
            assert choice[2:] in names, (name, choice)
for rule in rules:
    assert rule.split(',', 1)[0] in names, ('ruleset target', rule)
assert '非标端口' not in ini and 'Custom_Port_Direct' not in ini
assert '🇳🇱 荷兰节点' not in names and '🇹🇷 土耳其节点' not in names
assert '[]🇳🇱 荷兰节点' not in ini and '[]🇹🇷 土耳其节点' not in ini
for name in ['🛑 广告过滤', '🍃 应用净化']:
    assert next(g for g in groups if g.startswith(name + '`')).split('`')[1:] == ['select', '[]REJECT', '[]DIRECT']
for filename, policy, preceding, following in [
    ('Download_Tracker_Direct.yaml', '🎯 全球直连', '/Steam_CDN_Classical.yaml,28800', '/zoom.mrs,86400'),
    ('Developer_Container.yaml', '💻 开发者服务', '/onedrive.mrs,86400', '/github.mrs,86400'),
    ('Emby_Full.yaml', '🎥 Emby', '/primevideo.mrs,86400', '/spotify.mrs,86400'),
    ('Shopping_Overseas.yaml', '🛒 国外电商', '/paypal.mrs,86400', '/category-cryptocurrency.mrs,86400'),
]:
    legacy = root.joinpath('rule', filename).read_text(encoding='utf-8')
    migrated = []
    for entry in re.findall(r'^  - (.+)$', legacy, re.M):
        if entry.startswith('GEOSITE,'):
            migrated.append(f'{policy},clash-domain:{mrs_base}{entry.split(",", 1)[1]}.mrs,86400')
        else:
            migrated.append(f'{policy},[]{entry}')
    assert migrated and not any(filename in rule for rule in rules)
    start = rules.index(migrated[0])
    assert rules[start:start + len(migrated)] == migrated, filename
    assert rules[start - 1].endswith(preceding) and rules[start + len(migrated)].endswith(following), filename
    assert all(rules.count(rule) == 1 for rule in migrated), filename
social = root.joinpath('rule/Social_Media_IP.yaml').read_text(encoding='utf-8')
assert re.findall(r'^  - (.+)$', social, re.M) == ['GEOIP,twitter,no-resolve', 'GEOIP,facebook,no-resolve']
assert any('Social_Media_IP.yaml' in rule for rule in rules)
assert not any(',[]OR,' in r for r in rules)

telegram_source = 'https://raw.githubusercontent.com/hadesp/Custom_OpenClash_Rules/main/rule/Telegram_IP.yaml'
telegram_rule = '📨 Telegram,clash-ipcidr:' + telegram_source + ',28800'
assert rules.count(f'📨 Telegram,clash-domain:{mrs_base}telegram.mrs,86400') == 1
assert rules.count(telegram_rule) == 1
assert not any(',[]GEOIP,telegram' in rule for rule in rules)
assert rules.index(telegram_rule) < rules.index('🎯 全球直连,[]GEOIP,cn,no-resolve')
assert rules.index(telegram_rule) < rules.index('🐟 漏网之鱼,[]FINAL')
telegram = root.joinpath('rule/Telegram_IP.yaml').read_text(encoding='utf-8')
assert 'https://core.telegram.org/resources/cidr.txt' in telegram
telegram_cidrs = re.findall(r'^  - (.+)$', telegram, re.M)
official_telegram_cidrs = {
    '91.108.56.0/22', '91.108.4.0/22', '91.108.8.0/22', '91.108.16.0/22',
    '91.108.12.0/22', '149.154.160.0/20', '91.105.192.0/23', '91.108.20.0/22',
    '185.76.151.0/24', '2001:b28:f23d::/48', '2001:b28:f23f::/48',
    '2001:67c:4e8::/48', '2001:b28:f23c::/48', '2a0a:f280::/32',
}
assert len(telegram_cidrs) == 14 and set(telegram_cidrs) == official_telegram_cidrs
telegram_networks = [ip_network(cidr, strict=True) for cidr in telegram_cidrs]
assert sum(net.version == 4 for net in telegram_networks) == 9
assert sum(net.version == 6 for net in telegram_networks) == 5
for address in ('149.154.167.51', '91.108.56.130', '91.105.192.100', '2001:b28:f23d::1', '2a0a:f280::1'):
    assert any(ip_address(address) in net for net in telegram_networks), address
for address in ('223.5.5.5', '10.10.10.136', '2400:3200::1'):
    assert not any(ip_address(address) in net for net in telegram_networks), address
generic_proxy = next(i for i, r in enumerate(rules) if 'Custom_Proxy_Domain.yaml' in r)
for service in ['💾 OneDrive', '📢 谷歌FCM']:
    assert next(i for i, r in enumerate(rules) if r.startswith(service + ',')) < generic_proxy
shopping_pattern = re.search(r'^ruleset=🛒 国外电商,\[\]DOMAIN-REGEX,(.+)$', ini, re.M).group(1)
for host in ['amazon.com', 'www.amazon.com', 'www.amazon.co.jp', 'amazon.com.be', 'amazon.ie', 'amazon.co.za']:
    assert re.fullmatch(shopping_pattern, host), host
for host in ['aws.amazon.com', 'msh.amazon.com', 'amazon.cn', 'amazon.com.evil.test', 'notamazon.com']:
    assert not re.fullmatch(shopping_pattern, host), host
ai_rules = [r for r in rules if r.startswith('🤖 ')]
assert len(ai_rules) == 7
assert all(',clash-domain:' in r and r.endswith(',28800') for r in ai_rules)
assert all('https://blog.52052009.xyz/rules/ai/' in r for r in ai_rules)
assert rules.index(ai_rules[-1]) < next(i for i, r in enumerate(rules) if 'Custom_Direct_Domain' in r)
gemini_rules = [r for r in ai_rules if r.startswith('🤖 Gemini,')]
assert gemini_rules == ['🤖 Gemini,clash-domain:https://blog.52052009.xyz/rules/ai/Gemini_Full_Domain.yaml,28800']
assert rules.index(gemini_rules[0]) < rules.index(next(r for r in ai_rules if r.startswith('🤖 国外AI服务,')))
assert not any(re.search(r',\[\]GEOSITE,(openai|google-gemini|anthropic|bing|xai|category-ai-!?cn)$', r) for r in rules)
import sys
sys.path.insert(0, str(root / 'py'))
from update_full_ai_rules import check as check_ai_providers
check_ai_providers(root)
for filename, required_domains in {
    'ChatGPT_Domain.yaml': ['+.chatgpt.com', '+.openai.com', '+.oaistatic.com', '+.oaiusercontent.com', '+.chatgpt.livekit.cloud', 'cdn.openaimerge.com'],
    'Gemini_Extra_Domain.yaml': ['+.antigravity.google.com', 'businessaicode.googleapis.com', 'businessaicode.us.rep.googleapis.com', 'aiplatform.googleapis.com'],
}.items():
    content = root.joinpath('rule', filename).read_text(encoding='utf-8')
    domains = re.findall(r'^  - (.+)$', content, re.M)
    assert len(domains) == len(set(domains))
    assert set(required_domains).issubset(domains)
    assert not set(domains).intersection(['+.google.com', '+.googleapis.com', '+.gstatic.com', '+.cloudflare.com', 'accounts.google.com'])
    endpoint = 'Gemini_Full_Domain.yaml' if filename == 'Gemini_Extra_Domain.yaml' else filename
    assert any(endpoint in r for r in ai_rules)
assert '🔥 高倍率节点' in names and '🐢 低倍率节点' in names
academic = next(g for g in groups if g.startswith('📚 学术资源`'))
assert academic.startswith('📚 学术资源`select`[]🎯 全球直连`')
assert academic.split('`').count('[]🎯 全球直连') == 1
assert not any('category-scholar-!cn' in r for r in rules)
assert any('Google_Scholar.yaml' in r for r in rules)
payload = root.joinpath('rule/Academic_Overseas_No_Google.yaml').read_text(encoding='utf-8')
for forbidden in ['DOMAIN-SUFFIX,edu\n', 'DOMAIN-SUFFIX,edu.cn', 'DOMAIN-SUFFIX,ac.cn', 'cnki.net', 'wanfangdata.com.cn', ',cloudfront.net', ',cloudflare.com', 'scholar.google', ',bmc.com']:
    assert forbidden not in payload, forbidden
for required in ['nature.com', 'acs.org', 'rsc.org', 'wiley.com', 'science.org', 'sciencedirect.com', 'webofscience.com', 'silverchair-cdn.com', 'sciencedirectassets.com', 'els-cdn.com']:
    assert required in payload, required
yaml = root.joinpath('cfg/yaml/Custom_Clash_Full.yaml').read_text(encoding='utf-8')
yaml_rules = re.findall(r'^  - (.+)$', yaml.split('\nrules:\n', 1)[1], re.M)
assert len(yaml_rules) == 70
assert not re.search(r'\bgeosite\s*[:,]', yaml, re.I)
dns = yaml.split('\ndns:\n', 1)[1].split('\nproxy-providers:\n', 1)[0]
assert '  fake-ip-filter-mode: blacklist\n' in dns
assert [entry.strip("'") for entry in re.findall(r'^    - (.+)$', dns, re.M)] == [
    'rule-set:private', 'rule-set:apple-cn', 'rule-set:apple-pki', 'rule-set:category-games@cn',
    '+.captive.apple.com', '+.push.apple.com', '*.lan', '*.local', '+.pool.ntp.org',
    '+.msftconnecttest.com', '+.msftncsi.com', '+.stun.*.*', '+.edu.cn',
]
yaml_provider_text = yaml.split('\nrule-providers:\n', 1)[1].split('\nrules:\n', 1)[0] + '\n'
yaml_providers = dict(re.findall(r'^  ([^:\n]+):\n((?:    .+\n)+)', yaml_provider_text, re.M))
yaml_mrs = {name: definition for name, definition in yaml_providers.items() if '    format: mrs\n' in definition}
assert len(yaml_mrs) == 43
assert len(yaml_providers) == 59
dns_only = {'apple-cn', 'apple-pki'}
assert dns_only <= yaml_mrs.keys()
assert not {'google-cn', 'connectivity-check'} & yaml_mrs.keys()
for name, definition in yaml_mrs.items():
    assert '    behavior: domain\n' in definition
    assert f'    url: {mrs_base}{name}.mrs\n' in definition
    assert f'    path: ./rule_provider/{name}.mrs\n' in definition
    assert '    interval: 86400\n' in definition
    assert sum(rule.startswith(f'RULE-SET,{name},') for rule in yaml_rules) == (0 if name in dns_only else 1)
assert not {'Emby_Full', 'Shopping_Overseas'} & yaml_providers.keys()
assert yaml_rules[:2] == ['RULE-SET,private,🎯 全球直连', 'GEOIP,private,🎯 全球直连,no-resolve']
assert [rule.split(',')[1] for rule in yaml_rules if rule.startswith('GEOIP,')] == [
    'private', 'twitter', 'facebook', 'google', 'netflix', 'cn',
]
assert yaml_rules[2:4] == [f'DOMAIN,{host},Ⓜ️ 微软服务' for host in bing_search_hosts]
assert 'RULE-SET,bing,🤖 Copilot' in yaml_rules[4:]
assert 'RULE-SET,telegram,📨 Telegram' in yaml_rules
emby_start = yaml_rules.index('RULE-SET,category-emby,🎥 Emby')
assert yaml_rules[emby_start - 1:emby_start + 3] == [
    'RULE-SET,primevideo,🎥 PrimeVideo', 'RULE-SET,category-emby,🎥 Emby',
    'DOMAIN-SUFFIX,emby.media,🎥 Emby', 'RULE-SET,spotify,🎻 Spotify',
]
shopping_start = yaml_rules.index('RULE-SET,category-ecommerce,🛒 国外电商')
assert yaml_rules[shopping_start - 1:shopping_start + 5] == [
    'RULE-SET,paypal,💳 PayPal', 'RULE-SET,category-ecommerce,🛒 国外电商',
    f'DOMAIN-REGEX,{shopping_pattern},🛒 国外电商', 'DOMAIN-SUFFIX,media-amazon.com,🛒 国外电商',
    'DOMAIN-SUFFIX,ssl-images-amazon.com,🛒 国外电商', 'RULE-SET,category-cryptocurrency,🪙 加密货币',
]
assert 'RULE-SET,Telegram_IP,📨 Telegram,no-resolve' in yaml_rules
assert not any(rule.startswith('GEOIP,telegram,') for rule in yaml_rules)
telegram_provider = re.search(r'^  Telegram_IP:\n((?:    .+\n)+)', yaml, re.M).group(1)
assert '    behavior: ipcidr\n' in telegram_provider
assert '    url: ' + telegram_source + '\n' in telegram_provider
assert yaml_rules.index('RULE-SET,Telegram_IP,📨 Telegram,no-resolve') < yaml_rules.index('MATCH,🐟 漏网之鱼')
assert len(re.findall(r'^  - name:', yaml, re.M)) == 69
yaml_groups = dict(re.findall(r'^  - name: (.+)\n((?:(?!^  - name: |^\S).|\n)+)', yaml.split('\nproxy-groups:\n', 1)[1].split('\nrule-providers:', 1)[0], re.M))
assert len(yaml_groups) == 69
for name, block in yaml_groups.items():
    choices = re.findall(r'^      - (.+)$', block.split('\n    use:', 1)[0], re.M)
    assert len(choices) == len(set(choices)), (name, 'duplicate YAML choices')
    assert all(choice in yaml_groups or choice in ('DIRECT', 'REJECT', 'COMPATIBLE') for choice in choices), name
    if name in ai_nodes:
        for field in ('type: fallback', 'url: https://gemini.google.com/', 'expected-status: 200', 'interval: 300', 'max-failed-times: 3'):
            assert '    ' + field + '\n' in block, (name, field)
        re.compile(re.search(r'^    filter: (.+)$', block, re.M).group(1))
    if name in ['🤖 ' + service for service in ('ChatGPT', 'Gemini', 'Claude', 'Copilot', 'Grok', '国外AI服务')] + ['🇬 谷歌服务', '📢 谷歌FCM']:
        assert choices == yaml_ai_choices, (name, choices)
assert '非标端口' not in yaml and 'Custom_Port_Direct' not in yaml
assert 'example.invalid/placeholder' in yaml
print('62 Full INI groups, 70 ordered rulesets, 41 MRS rules, Telegram IP, Bing search, Gemini, client DNS and academic checks passed.')
