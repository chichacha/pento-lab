/* Pento Lab: Japanese for Japanese browsers, English otherwise.
 * Static copy is translated without replacing interactive elements.
 * Runtime labels use Pento.set so switching languages preserves the scene.
 */
(() => {
  'use strict';
  const dictionary = {
  "Where do the Pentos live?": "ペントたちはどこにすんでいるの？",
  "Pento Town": "ペントタウン",
  "Pento Town | Pento Lab": "ペントタウン | Pento Lab",
  "A little world in the making.": "ペントたちのまちを、すこしずつつくっています。",
  "Explore a miniature island, meet twelve pentomino friends, and enjoy twelve dialogue-free animated short stories.": "12人のペントたちが暮らす小さな島を散歩して、セリフのない12のショートアニメを楽しもう。",
  "In development": "まちづくりのとちゅう",
  "Town gallery": "まちのギャラリー",
  "Loading the town…": "まちをよみこんでいます…",
  "Meet the twelve again →": "12人のなかまたちにあう →",
  "View larger": "おおきくみる",
  "Open full-size image": "おおきなえをひらく",
  "Drag to orbit · Scroll or pinch to zoom · + / − keys": "ドラッグでくるくる · スクロールやピンチでおおきく・ちいさく · ＋ / − キー",
  "Play animation": "うごかす",
  "Pause animation": "とめる",
  "Discover": "発見する",
  "Pento Toolbox": "ペントのどうぐばこ",
  "Pento Discovery": "ペントの小さな発見",
  "Pento Toolbox | Pento Lab": "ペントのどうぐばこ | Pento Lab",
  "Pento Discovery — Did I even turn? | Pento Lab": "ペントの小さな発見 — 回ったのかな？ | Pento Lab",
  "Mathematical instruments": "数学の道具",
  "Little mathematical experiments": "小さな数学の実験",
  "Explore sixteen little tools, from a compass to a soroban.": "コンパスからそろばんまで、16種類の道具をのぞいてみよう。",
  "Turn Uncle Center and discover the secret of his symmetry.": "まんなかおじさんを回して、対称性のひみつを発見しよう。",
  "A little collection of animated tools from Pento Lab.": "ペントのちいさなどうぐばこ。うごくどうぐをみてみよう。",
  "You found our little toolbox! Pick a tool and see how it moves.": "ちいさなどうぐばこ、みつけたね！ すきなどうぐをえらんでみよう。",
  "Selected tool": "えらんだどうぐ",
  "Loading tools…": "どうぐをよみこんでいます…",
  "Previous tool": "まえのどうぐ",
  "Next tool": "つぎのどうぐ",
  "Reset view": "視点をもとに戻す",
  "Choose a tool": "どうぐをえらぼう",
  "Back to Uncle Center’s discovery →": "まんなかおじさんのはっけんへ →",
  "Roll dice · Shuffle": "サイコロでシャッフル",
  "Explore rotational symmetry with Uncle Center and his five squares.": "まんなかおじさんと5つのマスで、回転対称性を見つけよう。",
  "Pento Discovery · Rotational symmetry": "ペントの小さな発見 · 回転対称性",
  "Did I even turn?": "回ったのかな？",
  "Did I even turn? →": "回ったのかな？ →",
  "Uncle Center insists he turned. Can you tell?": "まんなかおじさんは回ったと言っています。わかるかな？",
  "Try a quarter turn": "90°回してみよう",
  "Original outline": "元の輪郭",
  "Tracked square": "印をつけたマス",
  "Loading the experiment…": "実験を読み込んでいます…",
  "↶ Turn 90°": "↶ 左に90°",
  "Turn 90° ↷": "右に90° ↷",
  "Mark one square": "マスに印をつける",
  "What do you notice?": "何に気づいたかな？",
  "Turn the shape and compare the outline.": "図形を回して、元の輪郭と比べてみよう。",
  "Uncle Center and a drawing compass": "まんなかおじさんとコンパス",
  "Loading Uncle Center and the compass…": "まんなかおじさんとコンパスを読み込んでいます…",
  "“I'm right here.”": "「ここにいるよ。」",
  "Uncle Center looks the same after every quarter turn.": "まんなかおじさんは90°回っても同じ形に見えます。",
  "Meet Uncle Center →": "まんなかおじさんに会う →",
  "Explore the compass →": "コンパスを見てみよう →",
  "Why does it work?": "どうしてかな？",
  "Rotational symmetry means a shape matches its original outline after a turn of less than 360°. The X pentomino matches after 90°, 180° and 270°.": "回転対称性とは、図形を360°未満の角度で回しても元の形と重なる性質です。Xのペントミノは90°、180°、270°回してもぴったり重なります。",
  "Distinct orientations by rotation": "回転による異なる向きの数",
  "Matching positions in a full turn (including the start)": "一周のうち重なる位置の数（開始位置を含む）",
  "Turn 90° anticlockwise": "反時計回りに90°回す",
  "Turn 90° clockwise": "時計回りに90°回す",
  "The shape is symmetric; Uncle Center's face and accessories need not be.": "図形は対称ですが、まんなかおじさんの顔や小物まで対称とは限りません。",
  "Explore the rest of the toolbox →": "道具箱の他の道具も見る →",
  "Reset": "リセット",

  "Layer columns": "層の列数",
  "Choose how many floor plans appear in each row.": "1行に並べる層の数を選びます。",
  "Auto": "自動",
  "Preview zoom": "プレビューの倍率",
  "Fit preview": "全体表示",
  "Fit width": "幅に合わせる",
  "Fit the image to the viewport width and scroll vertically.": "表示領域の横幅に合わせ、縦にスクロールして確認します。",
  "Show the whole image in the viewport.": "画像全体が見えるように表示します。",
  "Show the full-resolution image and scroll to inspect details.": "原寸で表示し、スクロールして細部を確認できます。",
  "Scrollable artwork preview": "スクロール可能な作品プレビュー",
  "Choose Layers to see separate top-down floor plans. Select all floors or an individual floor, then choose the number of columns for the entire sheet. Turn off Floor in artwork to crop the layers to their shared footprint. Fit preview shows the whole image, Fit width fills the viewport width, and 100% displays the full-resolution image. Scroll to inspect details. Save image or Save step exports the current view as a PNG.": "「層ごとの表示」で各層の平面図を確認できます。すべての層または1つの層を選び、全層表示では列数も設定できます。「作品に床を表示」をオフにすると、全層共通のピースの範囲に合わせて余白を切り取ります。「全体表示」で画像全体を確認し、「幅に合わせる」で横幅に合わせて表示、100%で原寸表示します。スクロールして細部を確認できます。「画像を保存」や「手順を保存」で現在の表示をPNGに書き出します。",
  "Coordinate guides": "座標ガイド",
  "C = column, R = row. Direct placement highlights the selected coordinates.": "Cは列、Rは行です。直接配置では選択した座標を強調表示します。",
  "Drop from above lands on the first obstruction. For an interlocking shape, choose Direct placement and set its column, row and base floor. The C and R guides on the floor show the selected coordinates. Click Place piece when it fits.": "上から落とすと、最初にぶつかる位置で止まります。組み合わせる形の場合は「直接配置」を選び、列、行、基準の層を指定します。床のCとRのガイドで選択中の座標を確認し、配置可能になったら「ピースを配置」を押します。",
  "Placement": "配置方法",
  "Placement mode": "配置方法",
  "Drop from above, or position a piece directly at a chosen floor.": "上から落とすか、選んだ層に直接配置します。",
  "Drop from above": "上から落とす",
  "Direct placement": "直接配置",
  "Column": "列",
  "Row": "行",
  "Base floor": "基準の層",
  "Column of the leftmost cube of the held piece.": "選んだピースの最も左側のマスの列です。",
  "Row of the front-to-back footprint anchor.": "選んだピースの奥行き方向の基準となる行です。",
  "Lowest floor occupied by the held piece; 1F touches the floor.": "選んだピースの最下段です。1Fは床に接する位置です。",
  "Place at the selected coordinates if the cells are free.": "重なりがなければ、指定した座標に配置します。",
  "Place piece": "ピースを配置",
  "Place it": "配置する",
  "Drop from above lands on the first obstruction. For an interlocking shape, choose Direct placement and set its column, row and base floor. Click Place piece when it fits.": "上から落とすと、最初にぶつかる位置で止まります。組み合わせる形の場合は「直接配置」を選び、列、行、基準の層を指定します。配置可能になったら「ピースを配置」を押します。",
  "In Direct placement, use the arrow keys to move horizontally, Page Up or Page Down for the base floor, and Enter to place.": "直接配置では矢印キーで水平移動、Page Up / Page Downで基準の層を変更、Enterで配置できます。",
  "Fit adapts the canvas to the current artwork or layer sheet.": "表示中の作品や層の平面図に合わせて画像の範囲を調整します。",
  "Save the current artwork or layer plan without advancing the step.": "現在表示している作品や層の平面図を保存します。手順番号は進みません。",
  "Save the current artwork or layer plan, then advance the step.": "現在表示している作品や層の平面図を保存して、次の手順番号に進みます。",
  "Include the floor in artwork or show the grid in layer plans. The editing guide stays visible in Edit.": "作品に床を含めるか、層の平面図にマス目を表示するか選びます。編集画面では床が常に表示されます。",
  "Height": "高さ",
  "Stack height": "立体の高さ",
  "Height is calculated from the stacked pieces.": "積み重ねたピースから高さを計算します。",
  "Layer": "層",
  "All floors": "すべての層",
  "Layers": "層ごとの表示",
  "Separate the sculpture into top-down floor plans.": "立体を層ごとの平面図に分けて表示します。",
  "Choose Layers to see the sculpture as separate top-down floor plans, from 1F upwards. Select all floors or one floor. Save image or Save step exports the current view as a PNG.": "「層ごとの表示」を選ぶと、1Fから順に立体を平面図に分けて表示します。すべての層、または1つの層を選べます。「画像を保存」や「手順を保存」で表示中の図をPNGとして保存します。",
  "Image framing": "画像の範囲",
  "Fit crops around the visible sculpture at the current angle.": "選んだ角度から見える作品全体に合わせます。",
  "Pixel count of the longer side of the PNG.": "PNG画像の長辺のピクセル数です。",
  "Extra space around the artwork.": "作品の周囲に余白を加えます。",
  "Portrait 3:4": "縦長 3:4",
  "Wide 4:3": "横長 4:3",
  "Margin": "余白",
  "PNG size": "PNGサイズ",
  "PNG dimensions": "PNGの縦横サイズ",
  "Drag to spin the view and scroll to zoom while editing. Image framing fits the visible sculpture at the chosen angle, independently of the editing zoom. Choose a shape, PNG size and margin, then preview the result.": "編集中はドラッグで視点を回転、スクロールで拡大・縮小できます。画像の範囲は編集画面のズームとは別に、選んだ角度から見える作品に合わせます。画像の形、サイズ、余白を選び、仕上がりをプレビューしましょう。",
  "The floor width and depth guide placement; the height grows as you stack pieces. Switch off Floor in artwork to crop around just the sculpture.": "床の幅と奥行きは配置の目安です。高さはピースを積み重ねると変わります。「作品に床を表示」をオフにすると、立体作品だけに画像の範囲を合わせます。",
  "Sweep workspace · Reset to defaults": "お掃除 · 制作室を初期化",
  "To start over completely, click the broom. It clears this studio's saved workspace, not your saved project files or language preference.": "最初からやり直すときはほうきのアイコンを押します。この制作室に記憶した作業内容を消去しますが、保存済みの作品ファイルと言語設定は変わりません。",
  "Example sculptures": "立体の作例",
  "5 × 6 × 2 solution": "5 × 6 × 2 の解",
  "Load the 5 × 6 × 2 solution": "5 × 6 × 2 の解を読み込む",
  "4 × 5 × 3 solution": "4 × 5 × 3 の解",
  "Load the 4 × 5 × 3 solution": "4 × 5 × 3 の解を読み込む",
  "Reset workspace": "制作室を初期化",
  "Pieces snap to squares and stay where you place them.": "ピースはマスにぴたっとはまり、置いた場所にとどまります。",
  "Make a sequence": "手順をつくる",
  "Clear recorded steps": "記録した手順を消去",
  "Clear recorded steps without changing your pieces or saved PNGs.": "ピースや保存済みPNGを変えずに、記録した手順を消去します。",
  "Record the current layout, save the numbered PNG, then advance the step.": "現在の配置を記録し、番号付きPNGを保存して次の番号に進めます。",
  "Name your project, for example flower. After each move, click Save step to save flower_001.png, flower_002.png and so on. Save image saves the current number without recording a step or advancing it.": "作品名（例：flower）を入力します。ピースを動かすたびに「手順を保存」を押すと flower_001.png、flower_002.png…と保存されます。「画像を保存」は現在の番号で保存するだけで、手順の記録や番号の更新は行いません。",
  "When you finish, click Save project once. The JSON uses your project name and includes the layout, next step number and editable snapshots of the recorded steps.": "完成したら「作品データを保存」を一度押します。JSONは作品名で保存され、配置、次の手順番号、編集できる手順の記録を保持します。",
  "Project name": "作品名",
  "Step": "手順番号",
  "Next PNG": "保存するPNG",
  "Choose location": "保存先を選択",
  "Choose a save location once to create a folder named after your project. Without a selected location, files go to your browser downloads with the same project-based names.": "保存先を一度選ぶと、作品名のフォルダが作成されます。保存先を選ばない場合も、同じ作品名のファイルがブラウザのダウンロードに保存されます。",
  "Name your project, for example flower. After each move, click Save step to save flower_001.png, flower_002.png and so on, and record a frame for your animation. Save image saves the current number without recording or advancing it.": "はじめに作品名（例：flower）を入力します。ピースを動かすたびに「手順を保存」を押すと flower_001.png、flower_002.png…と保存され、アニメーションのフレームも記録されます。「画像を保存」は現在の番号で保存するだけで、記録や番号の更新はしません。",
  "When you finish, click Save project once. The JSON uses your project name and includes the layout, next step number and recorded frames. Export GIF uses the same project name.": "完成したら「作品データを保存」を一度押します。JSONは作品名で保存され、配置、次の手順番号、記録したフレームを保持します。GIFも同じ作品名で書き出します。",
  "Save the current numbered PNG without advancing the step. (Ctrl+S)": "現在の番号でPNGを保存します。番号は進みません。（Ctrl+S）",
  "Record a frame, save the numbered PNG, then advance the step.": "フレームを記録し、番号付きPNGを保存して、次の番号に進めます。",
  "Name your project, for example tower. After each move, click Save step to save tower_001.png, tower_002.png and so on. Save image saves the current number without advancing it.": "はじめに作品名（例：tower）を入力します。ピースを動かすたびに「手順を保存」を押すと tower_001.png、tower_002.png…と保存されます。「画像を保存」は現在の番号で保存するだけで、番号は進みません。",
  "When the sequence is finished, click Save project once. The editable JSON uses the same project name and remembers the next step number.": "手順が完成したら「作品データを保存」を一度押します。編集用JSONは同じ作品名で保存され、次の手順番号も保持します。",
  "Save the current numbered PNG without advancing the step.": "現在の番号でPNGを保存します。番号は進みません。",
  "Save the numbered PNG, then advance the step.": "番号付きPNGを保存し、次の番号に進めます。",
  "Select folder": "フォルダを選択",
  "Use downloads": "ダウンロードに戻す",
  "Browser downloads": "ブラウザのダウンロード",
  "Workspace view": "作業画面の表示",
  "Edit": "編集",
  "Artwork preview": "作品プレビュー",
  "Artwork preview · Return to Edit to place pieces.": "作品プレビュー · ピースの配置は「編集」に戻って行います。",
  "Artwork as it will be saved": "保存する作品のプレビュー",
  "Preparing preview…": "プレビューを準備中…",
  "Reset style": "スタイルを初期化",
  "Reset appearance without changing your pieces": "ピースを変えずに見た目を初期設定に戻します",
  "Hatch the egg": "たまごを割ってみよう",
  "Close examples": "作例を閉じる",
  "See the change in Artwork preview. The editing guide stays visible in Edit.": "作品プレビューで仕上がりを確認できます。編集画面では盤面が常に表示されます。",
  "Choose colours, background and shape. Changing Board in artwork opens Artwork preview so you can see the result. Return to Edit to arrange pieces.": "配色、背景、画像の形を選びましょう。「作品に盤面を表示」を変更すると作品プレビューに切り替わります。ピースを並べるには「編集」に戻ります。",
  "Drag to spin the view and scroll to zoom. Changing Floor in artwork opens Artwork preview so you can see the result. Return to Edit to arrange pieces.": "ドラッグで視点を回転、スクロールで拡大・縮小。「作品に床を表示」を変更すると作品プレビューに切り替わります。ピースを配置するには「編集」に戻ります。",
  "Choose Select folder to save your PNGs and project JSON together. If folder selection is not supported, files use your browser downloads as usual.": "「フォルダを選択」でPNG画像と作品データを同じ場所に保存できます。対応していないブラウザでは通常どおりダウンロードされます。",
  "Pento Lab — Five squares. Endless possibilities.": "Pento Lab — 5つのマス、無限の可能性。",
  "Five squares. Endless possibilities.": "5つのマス、無限の可能性。",
  "Explore": "見る",
  "A little world for twelve little friends.": "12人の仲間たちが暮らす、小さな世界。",
  "Explore the island by day, at sunset and after dark, and enjoy twelve little animated stories.": "昼、夕暮れ、夜の島を散歩して、12の小さなアニメのお話を楽しもう。",
  "Visit Pento Town →": "ペントタウンへ →",
  "Pento Castles": "ペントのお城",
  "How many pieces built this castle?": "このお城、ピースは何個？",
  "Twelve clay castles, twelve little challenges. Count the pieces and find the friends from Oz.": "12のねんどのお城で、ピースを数えたり、オズの仲間をさがしたりしてみよう。",
  "Visit the castles →": "お城を見にいく →",
  "Pento Lab on YouTube Shorts ↗": "YouTubeショートでPento Labを見る ↗",
  "Create": "つくる",
  "Meet the twelve": "12人の仲間たち。",
  "Character gallery": "キャラクターギャラリー",
  "Give our 3D friends a spin and discover them from every angle.": "3Dの仲間をくるっと回して、いろんな角度から見てみよう。",
  "Solution gallery": "解のギャラリー",
  "Hint Gallery": "ヒントギャラリー",
  "Watch Pento Town Season 2, try a halfway puzzle hint, then play the full puzzle in the app.": "ペントタウン シーズン2を見て、半分埋まったパズルのヒントに挑戦。続きはアプリで遊ぼう！",
  "Watch the twelve friends find their places. Then see if you can work out where the pieces fit.": "12人の仲間が自分の場所を見つけていくお話を見よう。そのあとは、パズルのヒントに挑戦！",
  "Pento Town · Season 2": "ペントタウン · シーズン2",
  "Twelve friends come together to complete one puzzle, one piece at a time. · 2 min 35 s": "12人の仲間がひとりずつ集まって、ひとつのパズルを完成させるお話。 · 2分35秒",
  "Film coming soon": "動画は準備中です",
  "Play Pento Town Season 2": "ペントタウン シーズン2を再生",
  "Play film": "動画を再生",
  "Watch on YouTube ↗": "YouTubeで見る ↗",
  "Your turn!": "今度はきみの番！",
  "Hint Gallery | Pento Lab": "ヒントギャラリー｜Pento Lab",
  "Six pieces in, six to go. Can you work out where the remaining pieces fit?": "6個は入っているよ。残りの6個はどこに入るかな？",
  "Six pieces in, six to go. Try a hint and play the puzzle in the app.": "6個は入っているよ。残りは6個。ヒントを見て、アプリで遊んでみよう！",
  "Six pieces in, six to go. Roll the dice for a new pentomino hint, then play the puzzle in the app.": "6個は入っているよ。残りは6個。サイコロで別のヒントを見て、アプリで遊んでみよう！",
  "Pentomino hint: six pieces placed and six outside": "ペントミノのヒント：盤面に6個、外に6個",
  "Loading hints and 3D models…": "ヒントと3Dモデルを読み込んでいます…",
  "Ready for the full puzzle?": "パズルの続きはアプリで！",
  "Visit the dice in the Pento Toolbox": "ペントのどうぐばこにいるサイコロに会いに行く",
  "↻ Turn": "↻ 回す",
  "⇄ Flip": "⇄ 裏返す",
  "Start again": "はじめから",
  "Friends looking for their places": "場所を探している仲間たち",
  "Keyboard: arrows move, R turns, F flips, Enter places, Esc puts back.": "キーボード：矢印で移動、Rで回す、Fで裏返す、Enterで置く、Escで戻す。",
  "Play the Pentomino App Series ↗": "ペントミノ パズル シリーズで遊ぶ ↗",
  "How many ways can the twelve fit together? Explore the hints →": "12人が並ぶと、何通り？　ヒントギャラリーへ →",
  "6 × 10 puzzle": "6 × 10 のパズル",
  "Explore 2,339 ways to arrange the twelve pieces on one board.": "6×10の盤面。2,339通りの並び方を眺めよう。",
  "Illustration studio": "イラスト制作室",
  "Arrange pieces freely to create flat illustrations and diagrams.": "ピースを自由に並べて、平面のイラストや説明図を作る。",
  "Sculpture studio": "立体制作室",
  "Build sculptures, then capture them from your favourite angle.": "積み重ねて立体を作り、好きな視点で画像にしよう。",
  "Export your artwork as PNG images or save editable JSON files to keep creating and sharing.": "作品はPNG画像や編集用JSONとして保存できます。続きを作ったり、共有したりして楽しもう。",
  "← Pento Lab": "← Pento Lab",
  "Explore Pento Lab": "Pento Labを見る",
  "12 characters": "12人の仲間",
  "Solution gallery →": "解のギャラリー →",
  "← 12 characters": "← 12人の仲間",
  "Each friend is made of five squares. Give them a spin and take a peek from every side.": "みんな、5つの四角でできています。くるっと回して、表も裏も、のぞいてみよう。",
  "Character showcase": "キャラクターの立体展示",
  "3D character viewer": "キャラクターの3D表示",
  "Loading character…": "キャラクターを読み込んでいます…",
  "Previous character": "前のキャラクター",
  "Front": "正面",
  "Back": "うらを見る",
  "Auto-spin": "自動で回す",
  "Next character": "次のキャラクター",
  "Drag in any direction to orbit · Arrow keys work too": "上下左右にドラッグして視点を変えよう · 矢印キーでも操作できます",
  "Uncle Center": "まんなかおじさん",
  "Squares": "マス",
  "Orientations": "向きの数",
  "Shape": "かたち",
  "Who shall we meet?": "だれに会いに行く？",
  "3D puzzle of twelve characters. Select a piece to meet its character.": "12人の立体パズル。タップしてキャラクターを選ぶ",
  "Loading puzzle…": "パズルを読み込んでいます…",
  "Choose a character": "キャラクターを選ぶ",
  "How many ways can the twelve fit together? Explore the solutions →": "12人が並ぶと、何通り？　解のギャラリーへ →",
  "How many ways can they fit?": "何通りの並び方がある？",
  "Same twelve friends, different arrangements. Watch them swap places in a 6 × 10 world.": "同じ12人、違う並び方。6 × 10 の世界で、仲間たちの席替えを見てみよう。",
  "SOLUTION": "解",
  "Level —": "レベル —",
  "6 × 10 puzzle in 3D": "6×10の立体パズル",
  "Loading solutions and 3D models…": "解答と3Dモデルを読み込んでいます…",
  "← Previous": "← 前の解",
  "▶ Autoplay": "▶ 自動で見る",
  "Next →": "次の解 →",
  "Shuffle": "ランダム",
  "Front view": "正面から見る",
  "Solution number": "解の番号",
  "Solution": "解",
  "← Meet the characters one by one": "← じっくり、一人ずつ会ってみる",
  "Meet the twelve | Pento Lab": "12人の仲間たち。｜Pento Lab",
  "Solution gallery | Pento Lab": "解のギャラリー｜Pento Lab",
  "PentoFigure | 2D illustration | Pento Lab": "PentoFigure｜2Dイラスト｜Pento Lab",
  "PentoStack | 3D illustration | Pento Lab": "PentoStack｜3Dイラスト｜Pento Lab",
  "2D illustration": "2Dイラスト",
  "3D illustration": "3Dイラスト",
  "How to use": "使い方",
  "Board": "盤面",
  "Columns": "列",
  "Rows": "行",
  "Show": "表示",
  "Gravity": "重力",
  "Piece": "ピース",
  "Rotate": "回転",
  "Flip": "反転",
  "Duplicate": "複製",
  "Delete": "削除",
  "Undo": "元に戻す",
  "Redo": "やり直す",
  "Clear": "クリア",
  "Style": "スタイル",
  "Colours": "配色",
  "Original": "オリジナル",
  "Poster": "ポスター",
  "Sorbet": "ソルベ",
  "Ocean": "海",
  "Forest": "森",
  "Neon": "ネオン",
  "Pencil sketch": "鉛筆スケッチ",
  "Background": "背景",
  "White": "白",
  "Paper": "紙",
  "Night": "夜",
  "Dark gray": "ダークグレー",
  "Transparent": "透明",
  "Faces": "顔",
  "Letters": "文字",
  "3D view": "立体表示",
  "Save": "保存",
  "Name": "名前",
  "Fit": "ぴったり",
  "Square": "正方形",
  "Portrait 9:16": "縦長 9:16",
  "Wide 16:9": "横長 16:9",
  "Cell": "1マス",
  "Drag a piece onto the board.": "ピースを盤面にドラッグしてね。",
  "Examples": "作例",
  "How to build a figure": "作品のつくり方",
  "↑ Back to workspace": "↑ 制作画面へ",
  "Pick a piece": "ピースを選ぶ",
  "Drag it from the side tray to the board, or just tap it. Use as many of each as you like.": "トレイから盤面にドラッグするか、タップして追加。好きなピースを何個でも使えます。",
  "Turn or flip": "回転・反転",
  "Press Rotate or Flip. The face always stays the right way up.": "「回転」や「反転」で向きを変えよう。顔はいつでも正しい向きになります。",
  "Drop it in": "ピースを置く",
  "Pieces snap to squares. Switch on Gravity to make them fall and stack.": "ピースはマスにぴったり合います。「重力」をオンにすると落ちて積み重なります。",
  "Shortcuts": "ショートカット",
  "or right-click": "または右クリック",
  "rotate": "回転",
  "flip": "反転",
  "remove, or drag the piece off the board": "削除（盤面の外にドラッグしてもOK）",
  "Arrows": "矢印キー",
  "nudge one square": "1マス移動",
  "duplicate": "複製",
  "undo / redo": "元に戻す / やり直す",
  "Making a how-to": "手順イラストを作る",
  "colours suit printed guides.": "の配色は印刷用の説明図にぴったりです。",
  "Share your work": "作品を共有する",
  "exports a PNG.": "でPNG画像を書き出します。",
  "keeps the editable layout as JSON; use": "で編集可能な配置をJSONとして保存します。",
  "to reopen it later or on another computer. Your last layout is saved only in this browser.": "で後から、または別のパソコンで開けます。最後の配置はこのブラウザだけに保存されます。",
  "Floor": "床",
  "Width": "横幅",
  "Depth": "奥行き",
  "Turn": "水平回転",
  "Tip": "前後回転",
  "Roll": "左右回転",
  "Remove": "取り除く",
  "View": "視点",
  "Corner": "斜め",
  "Top": "真上",
  "Pick a piece, then click the floor or another piece to stack it.": "ピースを選び、床や別のピースをクリックして積み重ねよう。",
  "Choose it from the side tray. It waits above the floor until you place it.": "トレイから選ぶと、配置するまで床の上に待機します。",
  "Turn, tip, roll": "3方向に回転",
  "Turn spins it, Tip lays it down or stands it up, Roll cartwheels it.": "「水平回転」で向きを変え、「前後回転」で寝かせたり立てたり、「左右回転」で横に転がします。",
  "Drop it": "落として置く",
  "Click the floor or a piece. On a phone, tap the same spot twice. Click a placed piece to pick it up.": "床やピースをクリックして配置。スマホでは同じ場所を2回タップします。置いたピースをクリックすると持ち上げられます。",
  "Look around and save": "視点を変えて保存",
  "turn": "水平回転",
  "tip": "前後回転",
  "roll": "左右回転",
  "remove the held piece": "持っているピースを取り除く",
  "put a picked-up piece back": "持ち上げたピースを元に戻す",
  "Pieces. Drag one onto the board, or tap to add it.": "ピース。盤面にドラッグするか、タップして追加します。",
  "2D illustration workspace": "2Dイラストの制作画面",
  "Example figures": "作例",
  "Pieces": "ピース",
  "3D illustration workspace": "3Dイラストの制作画面",
  "A piece being dragged to the board": "盤面にドラッグされるピース",
  "A piece being turned": "回転するピース",
  "A piece dropping onto a stack": "積み重ねたピースの上に落ちるピース",
  "A saved picture": "保存した画像",
  "The view spinning around a stack": "積み重ねたピースの周りを回る視点",
  "R or right-click": "R または右クリック",
  "PENTOMINO": "ペントミノ",
  "A playful companion to the Pentomino App Series: childhood puzzle pieces become twelve characters, with 3D galleries and creative tools.": "子どもの頃から遊んできたペントミノに、12人分の名前をつけてみました。3Dのキャラクターやパズル、作品づくりを楽しむサイトです。",
  "I gave the puzzle pieces names.": "いつものパズルに、名前をつけてみた。",
  "I thought it might be fun to give those twelve familiar pieces their own names. While I was at it, I gave them faces and personalities, too.": "そんな昔から見慣れている12種類のピースに、名前をつけてみたくなりました。せっかくなので、顔をつけて、性格まで考えてみることに。",
  "And that's how Pento Lab began: with a little bit of playfulness.": "そんなちょっとした遊び心から、Pento Lab が生まれました。",
  "Meet the twelve →": "12人に会いに行く →",
  "Pentomino App Series ↗": "ペントミノ パズル シリーズ ↗",
  "Five squares. Twelve personalities.": "5つのマス、12の個性。",
  "The puzzle behind Pento Lab": "Pento Lab の原点",
  "My dad explores the puzzle and its mathematics. I like imagining the little characters who live inside it. Pento Lab is a creative companion to his Pentomino App Series.": "父はペントミノの解き方や数学のふしぎを探究し、私はそのピースたちのことを想像して遊んでいます。Pento Lab は父のペントミノ パズル シリーズから生まれた、もうひとつの遊び場です。",
  "Explore the Pentomino App Series": "ペントミノ パズル シリーズを見る",
  "Read the Pentomino Quest preface": "Pentomino Quest の前書きを読む",
  "Growing up, we had a wooden pentomino puzzle my dad had made. Fitting all the pieces back in the box was a puzzle in itself. My little sister had her own way of solving the puzzle: hide a few pieces!": "子どもの頃、家には父が木で作ったペントミノのパズルがありました。全部きれいに箱に収めるのも一苦労。妹には妹なりの解き方があったようで、時々ピースを隠していました（笑）。",
  "Save project": "作品データを保存",
  "Open project": "作品データを開く",
  "Save image": "画像を保存",
  "Save the image": "画像を保存する",
  "Choose colours, background and shape, then press Save image.": "配色、背景、画像の形を選んで「画像を保存」を押そう。",
  "save image": "画像を保存",
  "Drag to spin the view and scroll to zoom, then press Save image.": "ドラッグで視点を回転、スクロールで拡大・縮小。「画像を保存」で書き出します。",
  "Save step": "ステップ保存",
  "Download one PNG without changing the filename.": "PNG画像を1枚保存します。ファイル名は変わりません。",
  "Download one PNG and advance the filename.": "PNG画像を1枚保存し、ファイル名の番号を1つ進めます。",
  "Save the editable composition as JSON.": "編集できる作品データをJSONで保存します。",
  "Open a saved JSON project.": "保存したJSONの作品データを開きます。",
  "When the sequence is finished, give the completed composition its own name and click Save project once to keep an editable JSON file. There is no need to save a project for every image.": "手順のイラストがすべて完成したら、作品の名前をつけて「作品データを保存」を一度押すと、編集用のJSONファイルを保存できます。画像ごとに作品データを保存する必要はありません。",
  "Pencil sketch colours suit printed guides.": "鉛筆スケッチの配色は印刷用の説明図にぴったりです。",
  "Start with a name such as fig_001. After each move, click Save step. It downloads only a PNG (fig_001.png, fig_002.png, fig_003.png, …) and automatically advances the filename.": "名前を fig_001 などにして、1手ずつ「ステップ保存」を押します。PNG画像だけが保存され（fig_001.png、fig_002.png、fig_003.png…）、ファイル名の番号が自動で進みます。",
  "Start with a name such as step_001. After each move, click Save step. It downloads only a PNG (step_001.png, step_002.png, step_003.png, …) and automatically advances the filename.": "名前を step_001 などにして、1手ずつ「ステップ保存」を押します。PNG画像だけが保存され（step_001.png、step_002.png、step_003.png…）、ファイル名の番号が自動で進みます。",
  "Download one PNG without changing the filename. (Ctrl+S)": "PNG画像を1枚保存します。ファイル名は変わりません。（Ctrl+S）",
  "Record an animation frame, download one PNG, and advance the filename.": "アニメーションのフレームを記録し、PNG画像を保存してファイル名の番号を1つ進めます。",
  "Animation": "アニメーション",
  "0 frames recorded": "0 フレーム記録済み",
  "Preview & GIF": "プレビュー・GIF",
  "Close": "閉じる",
  "Animation frame preview": "アニメーションのフレームプレビュー",
  "Save a step to record your first frame.": "「ステップ保存」で最初のフレームを記録しましょう。",
  "Previous frame": "前のフレーム",
  "Next frame": "次のフレーム",
  "Play": "再生",
  "Select animation frame": "アニメーションのフレームを選択",
  "GIF settings": "GIF設定",
  "Frame duration (ms)": "フレームの間隔（ms）",
  "Final pause (ms)": "最後のフレームの追加停止時間（ms）",
  "Long edge": "長辺",
  "Loop": "ループ再生",
  "Export GIF": "GIFを書き出す",
  "Remove frame": "フレームを削除",
  "Clear frames": "全フレームをクリア",
  "Frames use the same canvas and the current image shape. Transparent backgrounds become white in GIFs.": "すべてのフレームは同じ範囲と現在の画像の縦横比で書き出します。GIFでは透明背景が白になります。",
  "Make a sequence or animation": "手順イラスト・アニメーションを作る",
  "Start with a name such as fig_001. After each move, click Save step. It downloads a PNG, records an editable animation frame, and advances the filename.": "名前を fig_001 などにして、1手ずつ「ステップ保存」を押しましょう。PNG画像を保存し、編集できるアニメーションのフレームを記録して、ファイル名の番号を自動で進めます。",
  "Open Preview & GIF to play the recorded frames, change the timing, remove unwanted frames, or export an animated GIF.": "「プレビュー・GIF」で記録したフレームを再生し、再生間隔を調整したり、不要なフレームを削除したり、GIFアニメーションを書き出したりできます。",
  "When you finish, give the composition a name and click Save project once. The JSON includes the final layout and recorded frames, so you can reopen the whole animation later.": "完成したら作品に名前をつけ、「作品データを保存」を一度押します。JSONには完成した配置と記録済みのフレームが含まれるので、あとからアニメーション全体を開き直せます。",
  "Board in artwork": "作品に盤面を表示",
  "Floor in artwork": "作品に床を表示",
  "The board stays visible while editing. This changes PNG and GIF output only.": "制作中は盤面が常に表示されます。この設定はPNG・GIFの書き出しにのみ反映されます。",
  "The floor stays visible while editing. This changes PNG output only.": "制作中は床が常に表示されます。この設定はPNGの書き出しにのみ反映されます。",
  "Choose colours, background and shape, then press Save image. The board stays visible while editing; Board in artwork controls whether it appears in PNG and GIF exports.": "配色、背景、画像の形を選んで「画像を保存」を押そう。制作中は盤面が常に表示されます。「作品に盤面を表示」でPNGやGIFに盤面を含めるか選べます。",
  "Drag to spin the view and scroll to zoom, then press Save image. The floor stays visible while editing; Floor in artwork controls whether it appears in PNG exports.": "ドラッグで視点を回転、スクロールで拡大・縮小。「画像を保存」で書き出します。制作中は床が常に表示されます。「作品に床を表示」でPNGに床を含めるか選べます。"
};
  const storageKey = 'pento-lab-language';
  // Use the browser's primary language on the first visit.
  // An explicit choice from the language switch always takes precedence.
  const browserLanguage = navigator.language || navigator.languages?.[0] || '';
  let language = /^ja(?:[-_]|$)/i.test(browserLanguage) ? 'ja' : 'en';
  try {
    const savedLanguage = localStorage.getItem(storageKey);
    if (savedLanguage === 'ja' || savedLanguage === 'en') language = savedLanguage;
  } catch { /* Storage may be unavailable; use the browser language. */ }

  const staticText = [];
  const staticAttrs = [];
  const dynamic = new Map();
  const switches = [];
  const t = (en, ja = en) => language === 'ja' ? (ja ?? en) : en;
  const own = (key) => Object.prototype.hasOwnProperty.call(dictionary, key);

  function write(el, attr, value) {
    value = String(value ?? '');
    if (attr) {
      if (el.getAttribute(attr) !== value) el.setAttribute(attr, value);
    } else if (el.textContent !== value) {
      el.textContent = value;
    }
  }

  function set(el, en, ja = en, attr = null) {
    let entries = dynamic.get(el);
    if (!entries) dynamic.set(el, entries = new Map());
    entries.set(attr, [en, ja]);
    write(el, attr, t(en, ja));
  }

  function apply() {
    document.documentElement.lang = language;
    for (const {node, en, ja, before, after} of staticText) {
      if (node.isConnected) {
        const value = before + t(en, ja) + after;
        if (node.nodeValue !== value) node.nodeValue = value;
      }
    }
    for (const {el, attr, en, ja} of staticAttrs) {
      if (el.isConnected) write(el, attr, t(en, ja));
    }
    for (const [el, entries] of dynamic) {
      if (!el.isConnected) { dynamic.delete(el); continue; }
      for (const [attr, [en, ja]] of entries) write(el, attr, t(en, ja));
    }
    for (const {group, en, ja} of switches) {
      group.setAttribute('aria-label', t('Language', '言語'));
      en.setAttribute('aria-pressed', String(language === 'en'));
      ja.setAttribute('aria-pressed', String(language === 'ja'));
    }
  }

  function select(value) {
    if (!['en','ja'].includes(value)) return;
    language = value;
    try { localStorage.setItem(storageKey, language); } catch { /* Keep the current tab usable. */ }
    apply();
  }

  function init() {
    const walker = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.parentElement.closest('script, style, noscript, [data-language-switch]')) continue;
      // Physical keycaps keep their printed labels in either language.
      if (node.parentElement.closest('kbd') && node.nodeValue.trim() !== 'Arrows') continue;
      const en = node.nodeValue.trim();
      if (!own(en)) continue;
      const start = node.nodeValue.indexOf(en);
      staticText.push({node, en, ja:dictionary[en], before:node.nodeValue.slice(0,start), after:node.nodeValue.slice(start+en.length)});
    }
    for (const el of document.querySelectorAll('[aria-label], [title], meta[name="description"]')) {
      for (const attr of ['aria-label','title','content']) {
        if (attr === 'content' && !el.matches('meta[name="description"]')) continue;
        const en = el.getAttribute(attr);
        if (en && own(en)) staticAttrs.push({el, attr, en, ja:dictionary[en]});
      }
    }
    for (const group of document.querySelectorAll('[data-language-switch]')) {
      group.classList.add('language-switch');
      group.setAttribute('role', 'group');
      const en = document.createElement('button');
      const ja = document.createElement('button');
      for (const [button, code, label, name] of [[en,'en','EN','English'],[ja,'ja','日本語','日本語']]) {
        button.type = 'button';
        button.lang = code;
        button.textContent = label;
        button.setAttribute('aria-label', name);
        button.addEventListener('click', () => select(code));
        group.append(button);
      }
      switches.push({group, en, ja});
    }
    apply();
  }

  // Keep browser-provided details intact, but localize our own validation errors.
  function error(err) {
    const message = String(err?.message ?? err);
    const known = {
      'Try a smaller cell size':'セルのサイズを小さくしてください。',
      'Could not encode PNG':'PNG画像を作成できませんでした。',
      'Invalid animation frame':'アニメーションのフレームが正しくありません。',
      'Invalid animation data':'アニメーションデータが正しくありません。',
      'No animation frames':'フレームがありません。',
      'Wait for the current export':'現在の書き出しが終わるまでお待ちください。',
      'not a PentoFigure file':'PentoFigure のファイルではありません。',
      'not a PentoStack file':'PentoStack のファイルではありません。',
      'the data is damaged':'データが破損しています。',
      'the floor size is wrong':'床のサイズが正しくありません。'
    };
    if (message.startsWith('this is not kit.glb (missing parts for ')) {
      return 'kit.glb の形式が正しくありません（必要なパーツがありません）：' + message.split(' for ')[1].replace(/\)$/, '');
    }
    return known[message] ?? message;
  }

  document.documentElement.lang = language;
  window.Pento = {t, set, init, error};
})();
