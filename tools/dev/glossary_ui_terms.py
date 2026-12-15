"""UI glossary, binding English for every JP term (ELF UI strings + M_MSG term strings).
One line: topic<TAB>JP<TAB>English<TAB>short<TAB>(empty)<TAB>note   (tabs after English may repeat)
  JP      = Japanese as glossary_ui_collect.norm() gives it (readable kana, NFKC: ＡＢ -> AB, ① -> 1).
            'group:JP' = English only for that group (help / label / tuto / elf ...), '@id' / 'e<vaddr>' = one string.
  short   = short form for a fixed cell (empty = the English fits, or no cell)
  note    = reason of a deviation from the US release ("US x": US says x) or other remark
Topics: sys, cmd, dlg, mil, dip, per, plot, stat, enum, date, opt, edit, help, event, tuto, name, data (debug field names).
Names of the game data (tactics, formations, structures, terrain, peoples) come from notes/glossary_data.md."""

T = r'''
# ---------------------------------------------------------------- system, buttons, save / load
sys	数値入力	Enter Number			US "Input Value"
sys	最小	Min
sys	最大	Max
sys	決定	OK
sys	ヘルプ	Help
sys	用語辞典へ	Glossary
sys	用語辞典	Glossary
sys	情報一覧	Info Lists
sys	情報	Info
sys	地図	Map
sys	進行	Proceed			US "Action" (button that starts the action phase)
sys	セーブ	Save
sys	ロード	Load
sys	フォーマット	Format
sys	閉じる	Close
sys	はい	Yes
sys	いいえ	No
sys	実行	OK			dialog button (US "OK")
sys	中止	Cancel
sys	環境設定	Settings
sys	ゲーム終了	End Game
sys	タイトル画面	Title Screen
sys	一覧	List
sys	全選択	Select All			US "Group"
sys	全解除	Clear All			US "Ungroup"
sys	頁送り	Page
sys	ソート	Sort
sys	ページ	Page
sys	頁	Page
sys	選択数	Selected			US "Choices"
sys	選択	Select
sys	次へ	Next
sys	作成完了	Done			US "OK"
sys	変更完了	Done			US "OK"
sys	設定完了	Done			US "End" / "OK"
sys	入力完了	Done			US "OK"
sys	編集完了	Done
sys	保存する	Save
sys	削除	Delete
sys	変更	Change			US also "Edit" / "Alter"
sys	新規	New
sys	解除	Release
sys	設定	Set			US "Settings"
sys	消去	Clear			US "Remove"
sys	取消	Remove
sys	エラー	Error
sys	その他	Other
sys	なし	None			US "No" in one list
sys	あり	Yes
sys	表示	Show
sys	非表示	Hide
sys	初期化	Reset
sys	スクロール	Scroll
sys	進行フェイズ	Action Phase	Action		US "Action" (phase name as on the banner)
sys	インストール	Install
sys	アンインストール	Uninstall
sys	セーブ情報ロード	Load Save Info			US "Load Saved Info"
sys	共通設定ロード	Load Common Settings
sys	環境設定ロード	Load Settings
sys	登録武将セーブ	Save Custom Officers			US "Save New Officers" (登録武将 = custom officers)
sys	登録武将ロード	Load Custom Officers			US "Load New Officers"
sys	アイテムコレクションロード	Load Item Collection
sys	アイテムコレクションセーブ	Save Item Collection
sys	イベントコレクションロード	Load Event Collection
sys	イベントコレクションセーブ	Save Event Collection
sys	ゲームクリア履歴ロード	Load Clear Record			US "Load Game History"
sys	ゲームクリア履歴セーブ	Save Clear Record			US "Save Game History"
sys	武将編集セーブ	Save Officer Edits
sys	武将編集ロード	Load Officer Edits
sys	登録アイテムセーブ	Save Custom Items
sys	登録アイテムロード	Load Custom Items
sys	トライアルストーリークリア履歴ロード	Load Trial Story Record
sys	トライアルストーリークリア履歴セーブ	Save Trial Story Record
sys	タイトル画面に戻る	Return to Title Screen
sys	三國志IX with パワーアップキット	Romance of the Three Kingdoms IX with Power Up Kit			game title (HDD / memory card); "Power Up Kit" without hyphen (style: no dash)
sys	三國志VIII	Romance of the Three Kingdoms VIII
sys	三國志VIII with パワーアップキット	Romance of the Three Kingdoms VIII with Power Up Kit
sys	三国志9wPKプレイデータ	RTK IX PUK Play Data			memory card data name
# ---------------------------------------------------------------- command names (menu order) and categories
cmd	軍事	Military
cmd	人材	Personnel
cmd	計略	Plots
cmd	外交	Diplomacy
cmd	任免	Appoint			US "Commands" (menu of advisor / rank / reward / award / execute / dismiss)
cmd	巡察	Patrol
cmd	商業	Commerce			US "Trade" and "Commerce"
cmd	開墾	Cultivate			US "Farm" and "Cultivate"
cmd	改修	Repair
cmd	徴兵	Draft
cmd	訓練	Drill
cmd	購入	Buy
cmd	売却	Sell
cmd	撤去	Demolish			US "Withdraw" (撤去 removes a structure)
cmd	出陣	March
cmd	建設	Build
cmd	輸送	Transport			US also "Transfer" (help)
cmd	委任	Delegate			US "District" / "Delegation" / "Normal": 委任 = delegating cities to a district
cmd	軍師	Advisor			US "Warlord" (軍師 = strategist; the US itself has "Advisor INT")
cmd	爵位	Rank
cmd	褒美	Reward
cmd	授与	Award
cmd	没収	Confiscate	Take		US "Seize" (clashes with the policy 施設攻略 Seize)
cmd	処断	Execute
cmd	追放	Dismiss
cmd	方針決定	Set Policy
cmd	育成	Train			US "Training" (command verb like Draft, Drill)
cmd	呼寄	Call
cmd	移動	Move
cmd	探索	Search
cmd	登用	Employ
cmd	偽報	Mislead
cmd	撹乱	Disrupt
cmd	激励	Inspire			US "Rally" (clashes with the tactic 鼓舞 Rally)
cmd	救援	Rescue
cmd	離間	Alienate
cmd	焼討	Raze
cmd	奪取	Raid
cmd	流言	Rumor
cmd	贈呈	Gift
cmd	要請	Request
cmd	返還	Exchange
cmd	勧告	Ultimatum	Demand		US "Warn" (勧告 = call on a force to surrender)
cmd	帰還	Return
cmd	攻撃	Attack
cmd	進軍	Advance			US "March" (same as 出陣)
cmd	退却	Retreat			US "Return" in one list
cmd	修行	Study			US "Training" / "City Training" (clashes with 育成 Train)
# ---------------------------------------------------------------- command dialogs
dlg	都市情報	City Info
dlg	都市武将	City Officers			US "Officer Info"
dlg	部隊情報	Unit Info
dlg	部隊武将	Unit Officers			US "Unit Officer"
dlg	勢力情報	Force Info
dlg	勢力武将	Force Officers			US "Force Officer"
dlg	軍団情報	District Info
dlg	軍団武将	District Officers			US "District Officer"
dlg	地域情報	Area Info
dlg	地域武将	Area Officers			US "Area Officer"
dlg	全武将	All Officers
dlg	全都市	All Cities
dlg	全勢力	All Forces
dlg	全部隊	All Units
dlg	全軍団	All Districts
dlg	全アイテム	All Items
dlg	全地域	All Areas
dlg	全官爵	All Titles
dlg	勢力爵位	Force Ranks			US "Force Title" (爵位 = rank)
dlg	勢力兵法	Force Tactics
dlg	勢力陣形	Force Formations
dlg	勢力船	Force Ships
dlg	中地図	Overview Map	Map		US "Progress/Map"
dlg	新爵位任命	New Rank Appointment	Appoint Ranks		US "Assign new rank"
dlg	アイテム情報	Item Info
dlg	武将情報	Officer Info
dlg	施設情報	Facility Info
dlg	勢力一覧	Force List
dlg	軍団一覧	District List
dlg	地域一覧	Area List
dlg	都市一覧	City List
dlg	施設一覧	Facility List
dlg	部隊一覧	Unit List
dlg	武将一覧	Officer List
dlg	アイテム一覧	Item List
dlg	兵法一覧	Tactic List
dlg	陣形一覧	Formation List
dlg	国号一覧	Kingdom List			US "Country List" (国号 = kingdom, glossary_data)
dlg	官爵一覧	Title List
dlg	爵位一覧	Rank List
dlg	工作物一覧	Structure List
dlg	対象一覧	Target List			US "Object List"
dlg	船一覧	Ship List
dlg	勢力選択	Select Force			US also "Confirm" / "New Force" (positional slips)
dlg	軍団選択	Select District
dlg	地域選択	Select Area
dlg	都市選択	Select City
dlg	施設選択	Select Facility
dlg	部隊選択	Select Unit
dlg	武将選択	Select Officer
dlg	アイテム選択	Select Item
dlg	兵法選択	Select Tactic
dlg	陣形選択	Select Formation
dlg	国号選択	Select Kingdom			US "Select Country"
dlg	爵位選択	Select Rank
dlg	工作物選択	Select Structure
dlg	対象選択	Select Target			US "Select Object"
dlg	船選択	Select Ship
dlg	建設地域選択	Select Build Area			US "Build District" (地域 = area)
dlg	障害物選択	Select Obstruction
dlg	実行武将	Officers			US "Officer" (the officers who carry out a command)
dlg	対象武将	Target Officer	Target
dlg	実行勢力	Acting Force
dlg	対象勢力	Target Force	Target
dlg	標的勢力	Enemy Force	Enemy		US "Object" (標的 = the force to be attacked)
dlg	回答勢力	Responding Force	Responder
dlg	対象地域	Target Area	Target
dlg	対象部隊	Target Unit	Target
dlg	対象施設	Target Facility	Target
dlg	標的施設	Enemy Facility	Enemy		US "Object" / "Target"
dlg	対象	Target
dlg	標的	Enemy Target	Target		標的 = the attack target of a coalition / request (対象 = Target)
dlg	条件	Terms			US "Conditions" (diplomacy terms)
dlg	回答	Reply			US "Response"
dlg	無条件	Unconditional	None		US "None"
dlg	現役軍師	Current Advisor	Current		US "Current"
dlg	増加兵役	Draft Pool Growth	Pool +		US "Pool Increase"
dlg	到着予定	Arrival	ETA		US "ETA"
dlg	到着	Arrival	ETA		US "ETA"
dlg	最高知力	Best INT			US "Max INT"
dlg	相場	Market Rate	Rate		US "Market"
dlg	個別任命	Appoint One by One	One by One		US "Individual"
dlg	空位任命	Fill Vacancies	Vacancies		US "Vacancies"
dlg	昇格任命	Promote All	Promote		US "Promote"
dlg	全解任	Dismiss All			US "Dismiss"
dlg	能力切替	Switch Stats			US "Change Abilities"
dlg	昇格	Promoted			US "Promoted" / "Promote"
dlg	降格	Demoted			US "Demoted" / "Demote"
dlg	委任内容	Delegation	Orders		US "Orders"
dlg	委任方針	District Policy	Policy		US "Policy"
dlg	通常委任	Normal
dlg	内政重視	Develop			US "Fortify" (the district does domestic work and stays at home)
dlg	勢力打倒	Conquer
dlg	施設攻略	Seize
dlg	総兵士	Total Troops
dlg	委任金	Gold
dlg	委任兵糧	Food
dlg	君主金	Ruler Gold
dlg	君主兵糧	Ruler Food
dlg	君主軍団	Ruler District
dlg	君主知力	Ruler INT
dlg	軍師知力	Advisor INT
dlg	大将統率	CMDR LDR
dlg	敵接近時	Enemy Near			US "Enemy" (what the unit does when an enemy comes near)
dlg	自主退却	Own Retreat			US "Retreat" (the commander may retreat on his own)
dlg	追撃	Pursuit
dlg	無視	Ignore
dlg	許可	Allow			US "Permit"
dlg	不可	Forbid			US "Disallow"
dlg	出陣時期	Departure	Depart		US "Begin March"
dlg	贈呈内容	Gift Contents	Gift		US "Details"
dlg	静観	Wait and See	Wait		US "Observe"
dlg	捕虜処遇	Prisoners			US "Judgement" / "Deal with Prisoners"
dlg	仕官処遇	Applicants			US "Employment" (officers who ask to serve)
dlg	捕虜	Prisoner			US "Prisoner" / "Prisoners"
dlg	引抜	Poach			US "Defect" (luring officers from other forces)
dlg	迎撃	Intercept
dlg	援軍	Reinforcements	Reinforce		US "Relief"
dlg	占領	Capture
dlg	売買	Barter
dlg	方針	Policy
dlg	暇人	Idle			US "Layabout"
dlg	勧告回答	Ultimatum Reply	Reply		US "Response"
dlg	贈呈回答	Gift Reply	Reply		US "Response"
dlg	返還決断	Exchange Decision	Decision		US "Decision"
dlg	返還回答	Exchange Reply	Reply		US "Response"
dlg	要請決断	Request Decision	Decision		US "Decision"
dlg	要請回答	Request Reply	Reply		US "Response"
dlg	在野登用	Employ Free Officer	Employ		US "Hire Officer" / "Enlist Free Officers"
dlg	内政選択	Domestic			US "Domestic" (blank in the help)
dlg	熟練/得意	Mastery / Specialty
dlg	指揮	Command			US "Control" / "Troops" (number of troops an officer can lead)
dlg	布陣	Deployment			US "Camp" (陣 Camp is a structure)
dlg	配置	Position
dlg	特徴	Traits			US "Stats" / "Weapon" / "Effects" / "Training" (positional, inconsistent)
dlg	説明	Description	Info		US "Brief" / "Use" / "Description"
dlg	詳細	Details
dlg	効果	Effect			US also "Special" / "Effects"
dlg	種類	Type
dlg	一騎討ち	Duel
# ---------------------------------------------------------------- military / battle
mil	陣形	Formation
mil	船	Ship
mil	前列	Front
mil	中列	Middle			US "Center" ("Mid Ranks" in the help)
mil	後列	Rear
mil	陸上	Land			US "Land" / "On Land"
mil	水上	Water			US "Water" / "On Water"
mil	命令	Orders
mil	事後命令	Next Orders			US "Secondary Orders"
mil	大将	Commander	CMDR		US "CMDR"
mil	兵士	Troops
mil	士気	Morale
mil	負傷兵	Wounded
mil	隊	Unit			suffix after a commander's name
mil	周辺	Nearby			US "Vicinity"
mil	移動中	Moving
mil	行軍中	Marching
mil	兵科	Troop Type
mil	目標	Goal
mil	目標2	Goal 2			US "Target 2"
mil	交戦1	Engaged 1
mil	交戦2	Engaged 2
mil	前線	Frontline			US "Front" (clashes with 前列 Front)
mil	守備隊	Garrison			US "Sentries"
mil	攻撃力	Offense			help: US "Offensive Power"
mil	守備力	Defense
mil	守備	Defense
mil	機動	Mobility			US "Move"
mil	対部隊	Vs. Units			US "Unit"
mil	対守兵	Vs. Garrison			US "Sentries"
mil	対城壁	Vs. Walls			US "Wall"
mil	対施設	Vs. Facilities			US "Facility"
mil	視界	Sight			US "Vision"
mil	視界半径	Sight Radius
mil	視界角度	Sight Angle
mil	攻撃範囲	Attack Range
mil	破壊力	Destructive Power	Destruction
mil	休憩	Rest
mil	回復	Recovery			US "Recover"
mil	狙撃	Sniping			US "Sharpshooter"
mil	連鎖	Combo
mil	同討	Friendly Fire			US "Subversion" (同士討ち)
mil	鬼人	Fiend			US "Devilry"
mil	鉄騎	Iron Cavalry			US "Iron Knight"
mil	藤甲	Rattan Armor			US "Caneshell"
mil	元戎	Repeating Crossbow	Crossbow		US "Balister"
mil	雲梯	Scaling Ladder	Ladder		US "Bridge"
mil	蛮兵	Barbarians			US "Barbarian"
mil	近衛	Imperial Guard			US "Guards" (label)
mil	偵察	Scouting			US "Scout"
mil	退却確実	Sure Retreat			US "Retreat Assured"
mil	罠	Trap
mil	陣	Camp
mil	関	Gate
mil	港	Port
mil	砦	Outpost
mil	櫓	Compound
mil	城塞	Fort
mil	柵	Barrier
mil	土砂	Obstacle
mil	土塁	Barricade
mil	石兵	Golems
mil	都市	City
mil	工作物	Structure
mil	施設	Facility
mil	障害物	Obstruction			US "Obstacle Types" (土砂 is Obstacle, glossary_data)
mil	歩兵	Foot
mil	騎兵	Horse
mil	弓騎	Horsebow			US "HorseBow"
mil	弩兵	Bow			US also "Archer" (help)
mil	水軍	Navy
mil	攻城	Siege
mil	知識	Protect			US (知識 class: Construct, Golems, Dismantle, Shield...)
mil	謀略	Schemes
mil	策略	Ploys
mil	歩兵系兵法	Foot Tactics
mil	騎兵系兵法	Horse Tactics
mil	弓騎系兵法	Horsebow Tactics
mil	弩兵系兵法	Bow Tactics
mil	水軍系兵法	Navy Tactics
mil	攻城系兵法	Siege Tactics
mil	知識系兵法	Protect Tactics
mil	謀略系兵法	Scheme Tactics
mil	策略系兵法	Ploy Tactics
mil	術策系兵法	Snare Tactics
mil	兵法	Tactics			US also "Tactic" / "Tactic Types"
mil	兵法1	Tactic 1
mil	兵法2	Tactic 2
mil	兵法3	Tactic 3
mil	系統	Class			US "Type" (tactic class)
mil	威力	Power
mil	熟練	Mastery			US "Level" / "Experience" (tactic proficiency)
mil	習得	Learned			US "Tactics"
mil	走舸	Ship
mil	正船	Main Ship
mil	輸船	Transport
mil	異船	Argosy			glossary_data (US "Other ship" in the label copy)
mil	正陣	Main Camp
mil	方陣	Square
mil	円陣	Circle
mil	鉤行	Hook
mil	守備重視	Defensive			US "Defense"
mil	迎撃	Intercept
# tactics (glossary_data.md, binding)
mil	奮戦	Strike
mil	奮闘	Assault
mil	奮迅	Melee
mil	突破	Sortie
mil	突進	Charge
mil	突撃	Onslaught
mil	騎射	Mounted			help: US "Mounted Archery"
mil	走射	Running			help: US "Running Archery"
mil	飛射	Flying			help: US "Flying Archery"
mil	斉射	Volley
mil	連射	Barrage
mil	連弩	Arrowstorm
mil	蒙衝	Ramship
mil	楼船	Arrowship
mil	闘艦	Warship
mil	井闌	Tower
mil	衝車	Ram
mil	投石	Catapult
mil	象兵	Elephants			glossary_data
mil	造営	Construct			glossary_data (US "Bargain")
mil	罠破	Dismantle
mil	教唆	Shield
mil	混乱	Confuse			tactic; as a status word: Confused (see enum)
mil	心攻	Cajole
mil	幻術	Illusion
mil	罵声	Taunt
mil	鼓舞	Rally
mil	治療	Heal
mil	妖術	Magic
mil	矢雨	Arrowrain
mil	矢嵐	Arrowgale
mil	強襲	Boarding			glossary_data (US "Wood Ram")
mil	強攻	Storm Boarding	Storm Board		glossary_data (US "Steel Ram")
mil	穴罠	Pit
mil	火罠	Fire			help: US "Fire Trap"
mil	水罠	Whirlpool
mil	岩罠	Rockslide
mil	落石	Rockfall			glossary_data (US "Catapult")
mil	射台	Platform			glossary_data (US "Tower")
mil	魚鱗	Cross
mil	鶴翼	Lure
mil	錐行	Wedge
mil	鋒矢	Mallet
mil	雁行	Wing
mil	箕形	Sniper
mil	長蛇	Quick
mil	方円	Guard
mil	無陣	Disarray			glossary_data (US "Null")
# peoples / terrain (glossary_data.md)
mil	倭	Wo
mil	烏丸	Wuwan
mil	羌	Qiang
mil	山越	Shanyue			glossary_data (US "Shan Yue")
mil	南蛮	Nanman
mil	森	Forest
mil	岩	Hills			glossary_data (US "Crags" here)
mil	土	Barren			glossary_data (US "Ground" / "Dirt")
mil	草	Plains			glossary_data (US "Grass")
mil	湿地	Swamp			glossary_data (US "Marsh" here)
mil	水域	Water
mil	橋	Bridge
mil	浅瀬	Shallows
mil	地形	Terrain
# ---------------------------------------------------------------- diplomacy
dip	友好	Relations
dip	険悪	Hostile
dip	不和	Uneasy
dip	中立	Neutral
dip	好意	Amicable
dip	信頼	Trusted
dip	敵対	Hostility			US "Enemy"
dip	連合	Coalition
dip	盟主	Leader			US "Coalition Leader"
dip	使者	Envoy
dip	期間	Period
dip	要請期間	Request Period	Period
dip	要請元	Requester			US "Requestor"
dip	連合期間	Coalition Period	Period
dip	親密	Rapport			US "Relation" (label) / "Rapport" (help)
dip	親密上昇	Rapport Up			US "Bond Increase"
dip	贈呈・回答	Gift: Reply			US "Gift - Response"
dip	要請・回答	Request: Reply
dip	要請・決断	Request: Decision
dip	返還・回答	Exchange: Reply
dip	返還・決断	Exchange: Decision
dip	勧告・回答	Ultimatum: Reply			US "Warn - Response"
dip	異民族	Foreign Tribes	Tribes
# ---------------------------------------------------------------- personnel
per	君主	Ruler
per	都督	Viceroy
per	一般	Officer
per	在野	Free
per	未発	Undiscovered	Hidden
per	未発見	Undiscovered
per	待機	Standby			US "Wait"
per	死亡	Dead
per	身分	Status
per	捕虜武将	Prisoners
per	武将	Officer
per	部隊	Unit
per	勢力	Force
per	軍団	District
per	地域	Area
per	州	Province			US "Territory" (glossary: provinces)
per	相国	Chancellor			US "Prime Minister" (丞相 is Prime Minister); ending post: head of state affairs
per	大元帥	Generalissimo	Marshal		US "War Minister" (ending post: head of military affairs)
per	元帥	Marshal			short form of 大元帥 (US "War Minister")
per	西域都護	Protector of the West	Protector		US "Foreign Minister" (ending post: head of the western regions)
per	都護	Protector			short form of 西域都護 (US "Foreign Minister")
per	後継者	Heir
per	後継	Heir
per	血縁武将	Relatives			US "Blood-related Officer"
per	登録武将	Custom Officer			US "New Officer" (登録武将 = officers made by the player)
per	新武将	New Officer
per	新勢力	New Force
per	担当	Player			US "Command" (forces the player controls)
per	担当勢力	Player Force
per	担当君主	Player Rulers	Players		US "Rulers"
per	使者	Envoy
per	官爵	Court Title	Title		US "Title" (glossary_data: court titles)
per	国号	Kingdom			US "Country" (glossary_data: kingdoms)
per	後漢	Later Han	Han		US "Han"
per	後漢皇帝	Han Emperor
per	商人	Merchant
per	役人	Official
per	仕官	Service			US "Years" / "Service" / "Employment"
per	俸禄	Stipend
per	功績	Merit			US "Deed"
per	助言	Advice
per	本拠	Capital
per	所属	Base			US (affiliation: the facility / force an officer belongs to)
per	所在	Location			US also "Current"
per	所有	Owner
per	所有・所在	Owner / Location
per	抜擢	Promotion			PUK (soldier promotion); US pair drifted
per	兵士抜擢	Soldier Promotion
per	兵士の抜擢	Soldier Promotion
per	勢力統合	Force Merging
per	勢力の統合	Force Merging
# ---------------------------------------------------------------- plots / events
plot	未使用	Unused
plot	容認	Approve
plot	白虎	White Tiger
plot	凶虎	Fierce Tiger			US "Violent Tiger"
plot	暴虎	Wild Tiger			US "Crazy Tiger"
plot	虎	Tiger
plot	熊	Bear
plot	大蛇	Serpent
plot	塩田	Salt Fields	Salt		US "Salt"
plot	織物	Textiles			US "Cloth"
plot	流通	Markets			US "Gold"
plot	貿易	Trade			US "Goods"
plot	放牧	Pasture			US "Horse"
plot	鉄鉱	Iron Ore	Iron		US "Ore"
plot	農地	Farmland			US "Rice"
plot	果樹	Orchards			US "Fruit"
plot	干害	Drought
plot	洪水	Flood
plot	凶作	Poor Harvest
plot	疫病	Plague
plot	馬賊	Raiders
plot	山賊	Bandits
plot	海賊	Pirates
plot	盗賊	Thieves
plot	江賊	River Pirates			US "Thugs"
plot	擁立する	Enthrone
plot	廃立する	Dethrone
plot	承諾	Accept			US "Agree" (x7) / "Accept"
plot	拒否	Refuse			US "Refuse" (x8) / "Reject"
plot	断念	Give Up			US "Abandon"
plot	戦う	Fight
plot	逃走	Flee			US "Run"
plot	討伐	Subdue
plot	斬る	Kill
plot	金%dを施す	Give %d Gold
plot	兵糧%dを施す	Give %d Food
plot	追加要求	Demand More			US "Demand Extra"
plot	金銭要求	Demand Money
plot	武力解決	Use Force			US "Solve by Force"
plot	頭脳解決	Use Wits			US "Solve by Wile"
plot	武力仲裁	Mediate by Force			US "Arbitrate with Force"
plot	平和仲裁	Mediate Peacefully			US "Arbitrate Peacefully"
plot	金%dで懐柔	Appease with %d Gold
plot	商人処断	Execute Merchant
plot	保護する	Protect			US "Take into Custody"
plot	処断する	Execute
plot	見逃す	Let Go			US "Pardon"
plot	処罰する	Punish			US "Runish" (typo)
plot	利用する	Use
plot	追い返す	Turn Away			US "Throw Out"
plot	届ける	Deliver
plot	届けない	Keep It			US "Do not deliver"
plot	追求する	Investigate			US "Pursue"
plot	追求しない	Let It Be			US "Do not pursue"
plot	迎える	Welcome			US "Greet"
plot	解放	Release
plot	イベント	Events	Event
# ---------------------------------------------------------------- stats, column headers
stat	統率	LDR			help title: Leadership
stat	武力	WAR			help title: War
stat	知力	INT			help title: Intelligence
stat	政治	POL			help title: Politics
stat	忠誠	LOY			help title: Loyalty
stat	統率経験	LDR Exp
stat	武力経験	WAR Exp
stat	知力経験	INT Exp
stat	政治経験	POL Exp
stat	経験	Experience	Exp
stat	能力	Stats			US "Ability" / "Abilities" / "Stats"
stat	能力経験	Stat Exp	EXP		US "EXP"
stat	能力限界	Stat Cap	MAX		US "MAX"
stat	最大能力	Max Stats			US "MAX Ability"
stat	能力上昇	Stat Gain
stat	育成P	TP			US (training points)
stat	獲得育成P	TP Earned			US "Earned TP" / "TP Value"
stat	最大獲得育成P	Max TP Earned			US "MAX TP Value"
stat	残り育成P %3dP	TP Left %3d			US "Remaining TP %3dP"
stat	兵法P	Tactic Pts			US "TacticP"
stat	体力	HP
stat	経済	Economy			US "Economics"
stat	戦力	Strength
stat	内政	Domestic			US "Domestics" / "Internal" / "Domestic Affairs" (BGM)
stat	状態	Status			US "Condition" (+ "State", "Country" slips); 状態 of units / facilities / items
stat	個人	Personal			US "Individual"
stat	列伝	Biography	Bio		US "Bio"
stat	護符	Charm
stat	護符1	Charm 1			US "Exp1"
stat	護符2	Charm 2			US "Exp2"
stat	護符3	Charm 3			US "Exp3"
stat	アイテム	Item
stat	金	Gold
stat	兵糧	Food
stat	信望	Repute
stat	民心	Trust
stat	収益	Revenue			US "Trade" / "Profit" (gold-income level of a city)
stat	収穫	Harvest			US "Farms" / "Harvest" (food-income level of a city)
stat	最大収益	Max Revenue	Max		US "Max"
stat	最大収穫	Max Harvest	Max		US "Max"
stat	耐久	Durability	DUR		US "DEF" / "Defenses" (clashes with 守備 Defense)
stat	最大耐久	Max Durability	Max DUR		US "Max" / "MAX DEF"
stat	最小耐久	Min Durability	Min DUR		US "MIN DEF"
stat	人口	Population	POP		US "POP"
stat	兵役人口	Draft Pool			US "Draft Pool" / "D. Pool"
stat	一般人口	Civilians			US "Non D. Pool"
stat	合計兵士	Total Troops
stat	戦闘力	Combat Power	Power		US "Strength"
stat	金支出	Gold Expense	Expense		US "Expense"
stat	金収入	Gold Income	Income		US "Income"
stat	予想金	Projected Gold	Projected		US "Projection" / "Gold Projection"
stat	兵糧支出	Food Expense	Expense		US "Usage"
stat	兵糧収入	Food Income	Income		US "Harvest"
stat	予想兵糧	Projected Food	Projected		US "Projection" / "Food Projection"
stat	支出	Expense			US "Expense" / "Usage"
stat	収入	Income			US also "Harvest"
stat	予想	Projected			US "Projection"
stat	金収支	Gold Balance			US "Income"
stat	兵糧収支	Food Balance			US "Harvest"
stat	軍団金	District Gold
stat	軍団兵糧	District Food
stat	充足	Supply			US "Profit" / "Storage"
stat	隣接	Adjacent			US "Border"
stat	外交	Diplomacy
stat	要請	Request
stat	地図	Map
stat	性格	Personality
stat	性別	Gender
stat	生年	Birth Year			US "Birthyear" / "Year" / "Birth"
stat	年齢	Age
stat	寿命	Lifespan			US "Life"
stat	健康	Health
stat	義理	Honor			US "Duty" / "Obligation" (clashes with 忠義 Duty)
stat	野望	Ambition
stat	相性	Affinity			US "Match" / "Compatibility"
stat	親	Parent
stat	子	Child
stat	信念	Creed
stat	内面	Nature
stat	関係	Ties			US "Social" / "Relationship"
stat	顔	Face
stat	名前	Name
stat	姓	Surname			US "Last"
stat	名	Given Name			US "First"
stat	字	Courtesy Name	Style		US "Age" (the US dropped courtesy names)
stat	ルビ	<empty>
stat	姓・名・字	Names			US "Name"
stat	登場年	Debut Year	Debut		US "Join"
stat	登場	Appears			US "Appear" / "Join"
stat	未登場	Hidden
stat	就任	Holder			US "Control" (officer holding the title)
stat	特性	Trait			US "Weapon" / "Weapons"
stat	得意	Specialty
stat	強さ	Strength
stat	上昇	Increase			US "Up"
stat	効果1	Effect 1			US "Experience1"
stat	信用	Credit			US "Trust" (clashes with 民心 Trust)
stat	費用	Cost
stat	方向	Direction
stat	ランク	Rank
stat	強弱	Strength			US "Strong-Weak"
stat	タイプ	Type
stat	種別	Type
stat	名称	Name			US "Title"
stat	歩兵熟練	Foot Mastery			US "EXP"
stat	騎兵熟練	Horse Mastery			US "EXP"
stat	弓騎熟練	Horsebow Mastery			US "EXP"
stat	弩兵熟練	Bow Mastery			US "EXP"
stat	水軍熟練	Navy Mastery			US "EXP"
stat	攻城熟練	Siege Mastery			US "EXP"
stat	知識熟練	Protect Mastery			US "EXP"
stat	謀略熟練	Scheme Mastery			US "EXP"
stat	策略熟練	Ploy Mastery
stat	忠誠上昇	Loyalty Up
stat	統率兵士	Troops Led			US "Command Potential"
# ---------------------------------------------------------------- status words / enumerations
enum	通常	Normal
enum	交戦	Engaged			US "In Battle" (help title: In Battle)
enum	足止	Halted			US "Stunned" (足止め = held in place)
enum	e453c30	Misled			偽報 as a unit status (command: Mislead)
enum	e453c40	Confused			混乱 as a unit status (tactic: Confuse)
enum	@10054	Confused			help title of the status 混乱
enum	潰走	Routed
enum	高揚	Elated			US "Excited"
enum	女	Female
enum	男	Male
enum	猪突	Impulsive
enum	剛胆	Bold			US "Steadfast"
enum	冷静	Calm
enum	慎重	Careful
enum	良	Good
enum	軽傷	Injured			US "Light"
enum	重傷	Badly Injured	Badly Hurt		US "Heavy" / "Heavily Hurt"
enum	不在	Absent			US "None" (no merchant)
enum	駐在	Visiting
enum	常駐	Resident			US "Permanent"
enum	即決	Resolve			US "Prompt" (creed)
enum	大志	Purpose
enum	忠義	Duty
enum	臨機	Balance
enum	功名	Fame
enum	我道	Own Way			US "Ambition" (clashes with 野望 Ambition)
enum	名馬	Horses
enum	武器	Weapons
enum	兵書	Manuals
enum	政書	Treatises
enum	史書	Annals
enum	経書	Scriptures
enum	論文	Essays
enum	医書	Medicine			US "Tomes" (医書 = medical books)
enum	奇書	Arcana			US "Scrolls" (奇書 = strange / occult books)
enum	玉璽	Seal
enum	宝物	Treasures
enum	装飾	Decorations
enum	初級	Beginner
enum	上級	Expert
enum	短い	Short
enum	普通	Normal
enum	一時停止	Pause
enum	速い	Fast
enum	遅い	Slow
enum	史実	Historical
enum	仮想	Fictional
enum	if	What If			US "IF"
enum	新	New
enum	ON	On
enum	OFF	Off
enum	南北	N/S			help title: North-South
enum	東西	E/W			help title: East-West
enum	標準	Standard			US "Normal"
enum	州制覇	Take Province	Province		US "Control"
enum	軍備	Armament			US "Military" (clashes with 軍事 Military)
enum	とても難しい	Very Hard
enum	難しい	Hard
enum	易しい	Easy
enum	とても易しい	Very Easy
enum	??	??
enum	大陸制覇型	Conquest Type	Conquest		US "Expansion Version"
enum	国内繁栄型	Prosperity Type	Prosperity		US "Development Version"
enum	非凡	Exceptional
enum	有能	Capable
enum	平凡	Ordinary
enum	未熟	Unskilled
enum	十分	Plenty
enum	程々	Moderate
enum	若干	A Little
enum	皆無	None
enum	劇的	Dramatic
enum	良好	Good
enum	不振	Poor
enum	傑出	Outstanding
enum	抜群	Excellent
enum	有望	Promising
enum	月並	Average
enum	厳格	Strict
enum	堅実	Steady
enum	親身	Caring
enum	現在	Current
enum	素質	Talent
enum	成果	Results
enum	余力	Reserve
# ---------------------------------------------------------------- dates, units
date	上旬	Early
date	中旬	Mid
date	下旬	Late
date	年	Year
date	月	Month
date	年生	Born
date	-10	-10
date	+10	+10
date	∞	=
date	***	***
date	○	=
date	◎	=
date	*	=
date	--	--
date	----	----
date	-----	-----
date	-------	-------
date	%d日	%d days			used for 1 too ("1 days"): the US has a separate "1 day" string
date	%d日後	in %d days			US "%d days"
date	他%2d	+%2d			US "+%d"
date	%2d都市	%2d Cities			US "%2d City"
date	%s建設	Build %s
date	金1につき兵糧%2d	%2d Food per Gold			US "%2d Food/Gold"
date	登録武将数  %3d/100	Custom Officers %3d/100			US "New Officers %5d/100"
date	登録アイテム数  %2d/50	Custom Items %2d/50
date	%sが所有	Held by %s
date	%sに埋伏	Hidden in %s
date	%s 戦略中	%s Planning			US "%s in Council"
# ---------------------------------------------------------------- options / game setup / title menu
opt	難易度	Difficulty			US "Level"
opt	攻略難度	Difficulty
opt	モード	Mode
opt	メッセージ表示	Message Speed
opt	BGM音量	BGM Volume			US "Sound"
opt	効果音音量	SE Volume			US "Sound Effects"
opt	効果音	Sound Effects
opt	振動機能	Vibration
opt	境界線	Boundaries
opt	レーダーマップ	Radar Map
opt	画面調整	Adjust Screen
opt	兵法画面	Tactics Display
opt	サウンド設定	Sound Settings			US also "Sound"
opt	スピーカータイプ	Speaker Type
opt	ステレオ	Stereo
opt	モノラル	Mono
opt	カーソル速度	Cursor Speed
opt	メッセージ	Messages			US "Message"
opt	BGM	BGM
opt	環境	Settings
opt	シナリオ	Scenario
opt	シナリオ選択	Select Scenario
opt	シナリオ概要	Scenario Overview
opt	開始前確認	Confirm Start			US "PreStart Confirmation"
opt	クリア条件	Clear Conditions	Conditions		US "Requirements"
opt	勝利条件	Victory Conditions
opt	敗北条件	Defeat Conditions
opt	チャレンジ	Challenge
opt	チャレンジシナリオ	Challenge Scenario
opt	チャレンジモード選択	Select Challenge Mode
opt	ストーリー	Story
opt	ステージ	Stage
opt	ストーリー選択	Select Story
opt	ストーリー概要	Story Overview
opt	ステージ選択	Select Stage
opt	ステージ概要	Stage Overview
opt	タイムアップ	Time Up
opt	中継点	Waypoint
opt	討死	Killed in Battle
opt	覇の章(曹家編)	Hegemony (House of Cao)
opt	情の章(孫家編)	Bonds (House of Sun)
opt	忠の章(劉家編)	Loyalty (House of Liu)
opt	武の章(呂布編)	Valor (Lu Bu)
opt	孝の章(馬超編)	Piety (Ma Chao)
opt	チュートリアル	Tutorial
opt	ムービー鑑賞	Movies
opt	BGM鑑賞	BGM
opt	アイテムコレクション	Item Collection			US "Items" in one list
opt	アイテム閲覧	View Items			US "Item List" / "View Items"
opt	アイテム収集率	Collected			US "Item%"
opt	ギャラリーメニュー	Gallery Menu			US "Gallery"
opt	初期メニュー	Main Menu
opt	登録メニュー	Registration Menu
opt	ジャンプリスト	Jump List
opt	布陣画面	Deployment Screen			US "Deployment"
opt	勢力地図選択	Select Force on Map			US "Select Force using Map"
opt	都市地図選択	Select City on Map			US "Select City using Map"
opt	武将データ	Officer Data
opt	進行報告	Progress Reports
opt	新しくゲームを始める	Start a New Game			US "New Game" (menu caption)
opt	データをロードする	Load Saved Data			US "Load Game"
opt	チュートリアルを始める	Start the Tutorial			US "Tutorial"
opt	チャレンジモードを始める	Start Challenge Mode			US "Challenge Scenario"
opt	新武将・新アイテムを登録する	Register New Officers and Items			US "New Officer"
opt	武将を編集する	Edit Officers
opt	ギャラリーを鑑賞する	View the Gallery			US "Gallery"
opt	チャレンジシナリオを始める	Start a Challenge Scenario
opt	トライアルストーリーを始める	Start a Trial Story
opt	新武将を登録する	Register a New Officer
opt	新アイテムを登録する	Register a New Item
opt	ムービーを鑑賞する	Watch Movies			US "Movies"
opt	BGMを鑑賞する	Listen to BGM			US "BGM"
opt	アイテムコレクションを見る	View the Item Collection			US "Item Collection"
# ---------------------------------------------------------------- officer / force / item editor (title side and PUK)
edit	登録武将作成	Create			US
edit	登録武将変更	Edit			US
edit	登録武将削除	Delete			US
edit	三國志VIII読込	Load RTK VIII Data	Load RTK VIII		US "Load RTK8 Data"
edit	生年一括調整	Shift Birth Years			US "Shift Birthyear"
edit	新武将登録	Register New Officer			US also "Register Officer" / "New Officer"
edit	武将作成	Create Officer			US "New Officer"
edit	名前入力	Enter Name			US "Name" / "Input Name"
edit	顔選択	Select Face
edit	生年設定	Set Birth Year			US "Year"
edit	内面設定	Set Nature			US "Nature"
edit	関係設定	Set Ties			US "Social"
edit	能力設定	Set Stats			US "Abilities" / "Ability"
edit	兵法設定	Set Tactics			US "Tactics"
edit	個人設定	Set Personal Data	Personal
edit	性格設定	Set Personality
edit	忠誠設定	Set Loyalty
edit	特性設定	Set Traits
edit	特性選択	Select Trait
edit	性格選択	Select Personality
edit	種類選択	Select Type
edit	CG選択	Select Picture
edit	CG	Picture
edit	新勢力作成	Create New Force	New Force		US "New Force"
edit	新勢力変更	Edit New Force			US "New Force" / "Change New Force"
edit	勢力変更	Change Ruler			US "Force" (changes the ruler of the new force)
edit	本拠変更	Change Capital			US "Base"
edit	武将配置	Place Officers	Place		US "Deploy"
edit	配置取消	Unplace			US "Undeploy"
edit	登場武将	Officers in Play	In Play		US "New Officer"
edit	漢字	Kanji			name-entry page (to be redone for English name entry)
edit	かな	Hiragana			name-entry page
edit	カナ	Katakana			name-entry page
edit	英数	Letters
edit	記号	Symbols
edit	同年齢武将	Same Age			US "Same Year"
edit	登録武将の生年	Birth Years			US "New Officer" (label of the birth-year shift)
edit	新アイテム登録	Register New Item
edit	アイテム作成	Create Item
edit	登録アイテム	Custom Item
edit	登録アイテム作成	Create Custom Item	Create
edit	登録アイテム変更	Edit Custom Item	Edit
edit	登録アイテム削除	Delete Custom Item	Delete
edit	武将が所有	Held by Officer
edit	地域に埋伏	Hidden in Area
edit	所在(アイテム)	Location (Item)
edit	エキスパート設定	Expert Settings
edit	敵戦力の設定	Enemy Strength
edit	ルール設定	Rule Settings
edit	部隊の命令	Unit Orders
edit	部隊の兵法	Unit Tactics
edit	武将の討死	Officer Deaths
edit	武将編集の反映	Use Officer Edits
edit	データ編集	Edit Data
edit	武将編集	Edit Officer
edit	軍団編集	Edit District
edit	都市編集	Edit City
edit	施設編集	Edit Facility
edit	障害物編集	Edit Obstruction
edit	編集	Edit
edit	都市兵法	City Tactics
edit	指導内容	Lessons
edit	指導方針	Teaching Style	Style
edit	指導武将	Instructor
edit	指導武将に任せる	Leave to Instructor
edit	兵法を編み出す	Devise a Tactic
edit	知識を授ける	Impart Knowledge
edit	集中講義を行う	Give Lectures
edit	特訓を行う	Special Training
edit	教練に参加する	Join the Drills
edit	手軽な兵法を学ぶ	Learn Easy Tactics
edit	難しい兵法を学ぶ	Learn Hard Tactics
edit	武術を鍛える	Train Martial Arts
edit	弓術を鍛える	Train Archery
edit	馬術を鍛える	Train Riding
edit	操船を学ぶ	Learn Seamanship
edit	敷設を学ぶ	Learn Engineering
edit	医術を学ぶ	Learn Medicine
edit	精神論を説く	Preach Willpower
edit	山奥にこもる	Retreat to the Hills
edit	能力報告	Stat Report
edit	訓練成果	Training Results
# ---------------------------------------------------------------- help-glossary titles only
help	環境設定	Settings
help	統率	Leadership
help	武力	War
help	知力	Intelligence
help	政治	Politics
help	忠誠	Loyalty
help	交戦	In Battle
help	南北	North and South
help	東西	East and West
help	攻撃力	Offensive Power
help	騎射	Mounted Archery
help	走射	Running Archery
help	飛射	Flying Archery
help	火罠	Fire Trap
help	鼓舞	Rally (Tactic)			US
help	落石	Rockfall (Facility Tactic)
help	射台	Platform (Facility Tactic)
help	一般	Officer (Status)			US
help	護符情報	Charm Info
help	船	Ship (Unit)			US
help	輸送	Transport			US "Transfer"
help	経験	Experience
help	熟練	Mastery			US "Experience" (clashes with 経験)
help	@10439	Defense (Unit)			US; 10393 is the formation stat
help	@10393	Defense (Formation)
help	委任	Delegate (Command)			US "District (Command)"
help	特徴	Tactic Traits			US "Tactic Training"
help	未作成です	(No entry yet)			placeholder entry
help	あ行	A			kana row header: replaced by Latin group headers (help-index decision)
help	か行	K
help	さ行	S
help	た行	T
help	な行	N
help	は行	H
help	ま行	M
help	や行	Y
help	ら行	R
help	わ行	W
help	軍師(命令)	Advisor (Command)
help	爵位(命令)	Rank (Command)
help	ゲーム終了	End Game
# ---------------------------------------------------------------- events, BGM
event	連環の計・前編	The Chain Stratagem, Part 1			US "Wang Yun's Plot - Beginning"
event	連環の計・後編	The Chain Stratagem, Part 2			US "Wang Yun's Plot - Ending"
event	三顧の礼・前編	Three Visits, Part 1			US "The Three Visits - Beginning"
event	三顧の礼・後編	Three Visits, Part 2			US "The Three Visits - Ending"
event	官渡の戦い	The Battle of Guan Du
event	赤壁の戦い	The Battle of Chi Bi
event	望蓬莱	Gazing at Penglai			US "Visit from the East" (Qin Shihuang's quest for the isles of the immortals)
event	封禅	The Feng and Shan Rites			US "A Prayer to Powers"
event	漢中王	King of Han Zhong
event	山陽公	Duke of Shan Yang			US "The Dethroned Emperor" (the title given to the last Han emperor)
event	出師の表	The Memorial on Deploying the Army	The Memorial		US "The Petition" (Zhuge Liang's 出師表)
event	五虎将軍	Five Tiger Generals
event	二喬	The Two Qiaos			US "Two Qiaos"
event	孫尚香	Sun Shangxiang
event	エンディング	Ending
event	オープニング	Opening
event	初期設定	Setup			US "Initial Settings"
event	シナリオオープニング	Scenario Opening
event	春・小勢力	Spring, Small Force			US "Spring - Small Force"
event	夏・小勢力	Summer, Small Force
event	秋・小勢力	Autumn, Small Force			US "Fall - Small Force"
event	冬・小勢力	Winter, Small Force
event	春・大勢力	Spring, Large Force
event	夏・大勢力	Summer, Large Force
event	秋・大勢力	Autumn, Large Force			US "Fall - Large Force"
event	冬・大勢力	Winter, Large Force
event	交戦・小勢力	Battle, Small Force			US "In Battle - Small Force"
event	交戦・大勢力	Battle, Large Force
event	進軍・小勢力	Advance, Small Force			US "Advancing - Small Force"
event	進軍・大勢力	Advance, Large Force
event	bgm:内政	Domestic Affairs
event	bgm:謀略	Intrigue			US "Trick Tactics"
event	事件	Incident
event	友情	Friendship
event	栄転	Promotion			US "Promotions"
event	bgm:外交	Diplomacy
event	プレエンディング	Prelude to the Ending			US "Pre-Ending"
# ---------------------------------------------------------------- tutorial chapter cards and hint titles
tuto	登用編	Employing Officers			card: US "Employing"
tuto	巡察編	Patrols
tuto	開墾・商業編	Cultivation and Commerce
tuto	徴兵編	Drafting
tuto	探索編	Searching
tuto	訓練編	Drilling
tuto	出陣編	Marching			US "Marching" / "Deployment"
tuto	命令変更編	Changing Orders
tuto	籠城編	Holding Out			US "Barricading"
tuto	捕虜処遇編	Dealing with Prisoners
tuto	ゲームの目的	Aim of the Game
tuto	ゲームの進め方	How to Play			US "Game Play"
tuto	情報の見方	Reading the Info Screens			US "Viewing information"
tuto	勢力と軍団	Forces and Districts
tuto	退却編	Retreating
tuto	水軍編	Navy
tuto	贈呈編	Gifts
tuto	建設編	Building
tuto	計略編	Plots
tuto	攻城編	Sieges
tuto	改修編	Repairs
tuto	下攻防戦	The Battle for <c25>Xia Pi</c>			card with a colour code
tuto	新野の戦い・はじめに	Battle of <c25>Xin Ye</c>: Introduction
tuto	新野の戦い・内政編	Battle of <c25>Xin Ye</c>: Domestic Affairs
tuto	新野の戦い・軍備編	Battle of <c25>Xin Ye</c>: Preparations
tuto	新野の戦い・出陣編	Battle of <c25>Xin Ye</c>: Marching
tuto	新野の戦い・攻城編	Battle of <c25>Xin Ye</c>: The Siege
tuto	はじめに	Introduction
tuto	内政編	Domestic Affairs
tuto	人材編	Personnel
tuto	外交編	Diplomacy
tuto	任免編	Appointments
tuto	目的は?	The Aim?			US "Aim of the Game"
tuto	マップ	Map			US "Jumping around"
tuto	tuto:中地図	Overview Map
tuto	金・兵糧	Gold and Food
tuto	商業と開墾	Commerce and Cultivation			US "Harvest and Trade"
tuto	1呼寄と移動	1. Call and Move
tuto	2探索と登用	2. Search and Employ
tuto	部隊と武将	Units and Officers
tuto	1計略のコツ	1. Plot Tips			US "1. What are Plots?"
tuto	2焼討と奪取	2. Raze and Raid
tuto	3離間と流言	3. Alienate and Rumor
tuto	4偽報と撹乱	4. Mislead and Disrupt
tuto	5激励と救援	5. Inspire and Rescue
tuto	外交とは?	What Is Diplomacy?
tuto	4褒美と授与	4. Reward and Award
tuto	5処断と追放	5. Execute and Dismiss
tuto	心得!	Keep in Mind!
tuto	3購入と売却	3. Buy and Sell
tuto	tuto:信望	Repute
tuto	tuto:爵位	Ranks
tuto	tuto:ゲーム終了	Ending the Game
tuto	育成編	Training			US "Training Points"
tuto	1育成のコツ	1. Training Tips
tuto	経験と護符	Experience and Charms
tuto	攻略のコツ	Strategy Tips			US "Secrets of War"
tuto	経験とは?	What Is Experience?
tuto	護符とは?	What Are Charms?
tuto	1巡察のコツ	1. Patrol Tips
tuto	内政の基本	Domestic Basics
tuto	2商業と開墾	2. Commerce and Cultivation
tuto	人口と収入	Population and Income
tuto	相場とは?	What Is the Market Rate?
tuto	4徴兵と訓練	4. Draft and Drill
tuto	士気とは?	What Is Morale?
tuto	耐久とは?	What Is Durability?
tuto	到着予定?	Arrival?
tuto	粘り強く!	Hold On!
tuto	1いざ出陣!	1. Into Battle!
tuto	宣戦布告?	Declaring War?
tuto	2武将選び	2. Picking Officers
tuto	選ぶコツ	Picking Tips
tuto	3兵法選び	3. Picking Tactics
tuto	連鎖とは?	What Is a Combo?
tuto	4陣形選び	4. Picking a Formation
tuto	効果とは?	What Do They Do?
tuto	5命令変更	5. Changing Orders
tuto	退却も必要	Retreat When Needed
tuto	6籠城のコツ	6. Holding Out
tuto	地の利?	Home Ground?
tuto	1建設のコツ	1. Building Tips
tuto	撤去とは?	What Is Demolish?
tuto	2施設を建設	2. Build a Facility
tuto	施設は重要	Facilities Matter
tuto	3障害物建設	3. Build Obstructions
tuto	時間を稼ぐ	Buying Time
tuto	大将は誰?	Who Commands?
tuto	使いどころ	When to Use Them
tuto	対象は誰?	Who Is the Target?
tuto	味方を守れ	Protect Your Allies
tuto	成功のコツ	Keys to Success
tuto	1外交のコツ	1. Diplomacy Tips
tuto	友好とは?	What Are Relations?
tuto	2贈呈のコツ	2. Gift Tips
tuto	3要請のコツ	3. Request Tips
tuto	4返還のコツ	4. Exchange Tips
tuto	すぐ交渉を	Negotiate at Once
tuto	5勧告のコツ	5. Ultimatum Tips
tuto	相手を選べ	Choose Your Target
tuto	1委任のコツ	1. Delegation Tips
tuto	委任方針?	District Policy?
tuto	2軍師の任命	2. Appoint an Advisor
tuto	お得な情報	Useful Info
tuto	3爵位の任命	3. Appoint Ranks
tuto	大将の条件	Who Can Command
tuto	忠誠100に!	Loyalty to 100!
tuto	5改修のコツ	5. Repair Tips
tuto	育成P?	TP?
# ---------------------------------------------------------------- names in the ELF (colour code \e[25b..\e[b kept)
name	\e[25b太公望\e[b・釣魚台	\e[25bTaigong Wang\e[b, Fishing Terrace			US "Tai Gong Wang-Fishing Dock"
name	\e[25b張良\e[b	\e[25bZhang Liang\e[b
name	博浪沙	Bo Lang Sha
name	楚・\e[25b荘王\e[b	\e[25bKing Zhuang\e[b of Chu			US "Chu-Zhuang Wang"
name	\e[25b屈原\e[b	\e[25bQu Yuan\e[b
name	\e[25b子産\e[b	\e[25bZichan\e[b			US "Zi Chan"
name	\e[25b介子推\e[b	\e[25bJie Zitui\e[b			US "Jie Zi Tui"
name	\e[25b項羽\e[b	\e[25bXiang Yu\e[b
name	伏波将軍	Wave Calming General			US "General Fu Bo" (Ma Yuan's title)
name	馬陵の戦	Battle of Ma Ling			US "Battle at Ma Ling"
name	長平の戦	Battle of Chang Ping			US "Battle at Chang Ping"
name	\e[25b田単\e[b	\e[25bTian Dan\e[b
name	\e[25b養由基\e[b	\e[25bYang Youji\e[b			US "Yang You Ji"
name	\e[25b李広\e[b	\e[25bLi Guang\e[b
name	\e[25b孫濱\e[b	\e[25bSun Bin\e[b
name	\e[25b太公望\e[b	\e[25bTaigong Wang\e[b			US "Tai Gong Wang"
name	\e[25b黄石公\e[b	\e[25bHuang Shigong\e[b			US "Huang Shi Gong"
name	\e[25b司馬穣且\e[b	\e[25bSima Rangju\e[b			US "Sima Rangqie" (穣苴 = Rangju)
name	\e[25b呉起\e[b	\e[25bWu Qi\e[b
name	\e[25b信陵君\e[b	\e[25bLord Xinling\e[b			US "Xin Lin Jun"
name	\e[25b管仲\e[b	\e[25bGuan Zhong\e[b
name	\e[25b晏嬰\e[b	\e[25bYan Ying\e[b
name	\e[25b商鞅\e[b	\e[25bShang Yang\e[b
name	\e[25b呂不韋\e[b	\e[25bLu Buwei\e[b			US "Lu Bu Wei" (glossary_data: Annals of Lu Buwei)
name	淮南王・\e[25b劉安\e[b	\e[25bLiu An\e[b, King of Huai Nan			US "Huai Nan King-Liu An"
name	\e[25b孔丘\e[b	\e[25bKong Qiu\e[b
name	\e[25b老子\e[b	\e[25bLaozi\e[b			US "Lao Zi"
name	\e[25b荘周\e[b	\e[25bZhuang Zhou\e[b
name	建業	Jian Ye			city name literal (tokens.py renames 秣陵); kept here for the record
name	劉	Liu			sample surname
# ---------------------------------------------------------------- debug / data-table field names (M_MSG labels)
data	商人常駐フラグ	Merchant Resident Flag			US "Merchant Flag"
data	中地図X座標	Map X			US "Mid-map X-Coordinates"
data	中地図Y座標	Map Y
data	有効フラグ	Valid Flag
data	色付き地域	Colored Area
data	色付き地域2	Colored Area 2
data	色付き勢力	Colored Force
data	色付き軍団	Colored District
data	色付き都督	Colored Viceroy
data	色付き大将	Colored Commander
data	色付き州域	Colored Province			US "Colored Territory"
data	色付き地域ナシ	Colored Area, None
data	色付き地域2ナシ	Colored Area 2, None
data	色付き国号	Colored Kingdom
data	色付き官爵	Colored Title
data	色付き君主	Colored Ruler
data	色付き本拠	Colored Capital			US "Colored Base"
data	色付き兵法	Colored Tactic
data	色付きアイテム	Colored Item
data	色付き武将	Colored Officer
data	色付き姓名	Colored Name
data	色付き姓	Colored Surname
data	色付き名	Colored Given Name
data	色付き字	Colored Courtesy Name			US "Colored Nick"
data	色付き施設	Colored Facility
data	適正武将	Suitable Officer			US "Appropriate Officer"
data	適正兵士	Suitable Troops
data	工作物番号	Structure ID			US "Structure Tag"
data	CG番号	Picture ID			US "CG Tag"
data	オブジェクトサイズX	Object Size X
data	オブジェクトサイズY	Object Size Y
data	工作必要兵法番号	Required Tactic ID			US "SNT Tag"
data	君主武将番号	Ruler Officer ID
data	君主顔番号	Ruler Face ID
data	連合フラグ	Coalition Flag			US "Coalition Plug" (typo)
data	連合盟主フラグ	Coalition Leader Flag
data	連合標的フラグ	Coalition Target Flag
data	旗番号	Flag ID
data	本拠都市番号	Capital City ID			US "Main Base Tag"
data	皇帝判定	Emperor Check			US "Emperor Judge"
data	ユーザー担当判定	Player Check			US "User Judge"
data	状態番号	Status ID
data	地域番号	Area ID
data	護符識別フラグ	Charm Flag			US "Charm Plug"
data	顔番号	Face ID
data	固有番号	Unique ID			US "Peculiarity Tag"
data	旧所属勢力番号	Former Force ID			US "Oldforce Tag"
data	大将フラグ	Commander Flag
data	血縁番号	Kin ID			US "Relative Tag"
data	旗文字番号	Flag Letter ID
data	登録	Registered			US "New"
data	必要官爵番号	Required Title ID			US "NecTitle Tag"
data	状態カウンター	Status Counter
data	策略カウンター	Ploy Counter			US "Strategy Counter"
data	目標X座標	Goal X
data	目標Y座標	Goal Y
data	目標マップオブジェクト番号	Goal Map Object ID
data	命令変更	Change Orders			US "Turn"
data	未接近	Not Engaged			US "Not Near"
data	国号番号	Kingdom ID			US "Country Tag"
data	州1番号	Province 1 ID			US "Territory 1 Tag"
data	州2番号	Province 2 ID
data	配置1	Position 1
data	配置2	Position 2
data	配置3	Position 3
data	配置4	Position 4
data	配置5	Position 5
data	現役	Serving			US "Officers" (officers on duty)
'''

def table():
    """[(topic, jp, en, short, note)] in file order."""
    out = []
    for line in T.splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        f = [x.strip() for x in line.split('\t')] + ['', '', '']
        note = ' '.join(x for x in f[4:] if x)
        out.append((f[0], f[1], f[2], f[3], note))
    return out
