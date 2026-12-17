"""Rebuild the offline demo data with `python scripts/build_site_demo.py`.

The papers, authors and passages below are fictional. The generator has no
application imports, network access, or dependency on a local paper library.
"""

import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / 'site' / 'demo' / 'data.js'


def page(heading, heading_en, point, translation, original):
    return dict(heading=heading, headingEn=heading_en, point=point,
                translation=translation, original=original)


PAPERS = {
    'passage': dict(
        label='段落检索', author='Lin', year=2020, primary=True,
        title='基于段落的长文档检索', titleEn='Passage Retrieval for Long Documents',
        summary='把长文档拆成段落并分别建立索引，让读者从与问题最相关的一段开始阅读。',
        pages=[
            page('摘要', 'Abstract', '将检索单位从整篇文档缩小到段落。',
                 '一篇长文档通常包含多个主题，整篇文档的得分很难反映某一处细节。我们为每个自然段分别建立索引，并保留它在文档中的位置。读者可以直接从匹配的段落开始核对答案。',
                 'A long document often covers several topics. A single score for the entire document rarely reflects a particular detail. We index each paragraph separately and retain its position in the document. Readers can begin checking an answer at the matching passage.'),
            page('构建索引', 'Building the index', '用章节标题补足短段落的主题信息。',
                 '我们按自然段切分正文，把小节标题放在每个段落的开头。例如，实验部分的“训练设置”能帮助检索器区分训练时间与推理时间。标题只参与检索，展示时仍保留原文。',
                 'We split the body into paragraphs and prepend the section heading to each passage. In the experiments section, for instance, “Training setup” helps the retriever distinguish training time from inference time. The heading is used for retrieval only. The displayed text remains unchanged.'),
            page('检索边界', 'Limits of a passage', '单段命中可能遗漏定义和条件。',
                 '当问题涉及“该方法”时，得分最高的段落往往只给出结果。方法名称可能出现在上一段，适用条件则写在下一段。单个段落可以指出从哪里读起，却未必包含完整的解释。',
                 'For a query about “this method”, the highest scoring passage often states only the result. The method may be named in the preceding paragraph and qualified in the next. A single passage can locate a starting point without providing a complete explanation.'),
        ]),
    'window': dict(
        label='上下文窗口', author='Chen', year=2021, primary=False,
        title='为检索段落补全上下文', titleEn='Context Windows around Retrieved Passages',
        summary='先找到命中段落，再按需向前后扩展阅读窗口，补全代词指向和实验条件。',
        pages=[
            page('摘要', 'Abstract', '检索时保留精度，阅读时补足上下文。',
                 '单段检索容易把结论与前文的定义分开。我们先定位相关段落，再把相邻段落放进同一个阅读窗口。检索器仍然按单段打分，读者却可以在原有语境中理解结果。',
                 'Retrieving one passage can separate a conclusion from an earlier definition. We first locate a relevant passage, then place adjacent paragraphs in a single reading window. The retriever still scores individual passages while the reader sees the result in context.'),
            page('窗口边界', 'Window boundaries', '遇到指代向前查找，在小节边界停止。',
                 '如果命中段落以代词开头，我们就向前多取一段。如果结尾引出了一个列表，我们会把列表一并保留。窗口到达下一个小节标题时停止扩展，以免引入无关主题。',
                 'If the matching paragraph opens with a pronoun, we include one preceding paragraph. If it introduces a list, we retain the list as well. Expansion stops at the next section heading to avoid bringing unrelated topics into the window.'),
            page('阅读示例', 'Reading in context', '比较扩展前后的答案是否指向同一方法。',
                 '命中段落只说“它减少了搜索时间”。加入前一段后，读者可以确定“它”指的是分层索引。若一次展示整个章节，读者还需要在多组结果中重新寻找这句话。',
                 'The matching passage says only that “it reduces search time”. With the previous paragraph in view, the reader can identify “it” as the hierarchical index. Showing the entire section would require the reader to find the sentence again among several results.'),
        ]),
    'page': dict(
        label='页码定位', author='Wang', year=2022, primary=True,
        title='长文档检索中的原文页码定位', titleEn='Finding Evidence in Long Documents',
        summary='为每个检索片段保留来源页码。即使同一句话出现多次，读者也可以返回正确的原文页。',
        pages=[
            page('摘要', 'Abstract', '在段落索引中加入原文页码。',
                 '我们在 Lin 等人（2020）的段落索引中加入了每个片段的来源页码。检索结果能直接指向原文页，读者可以对照上下文核实证据，无需在整篇文档中再次搜索。',
                 'We extend the passage index of Lin et al. (2020) with a page reference for each passage. A search result points directly to the original page. Readers can verify the evidence in context without searching the entire document again.'),
            page('保留页码', 'Keeping page references', '在文本合并之前记录页面边界。',
                 '解析文档时，我们先为每一页记录首尾字符的位置，再将各页文本合并。每个检索片段都能映射到与其字符范围重叠的页面。若片段跨页，索引同时保留两个页码。',
                 'We record the positions of the first and last characters of each page before merging the text. Each retrieved passage maps to the pages that overlap its character range. If a passage crosses a page boundary, the index retains both references.'),
            page('重复文本', 'Repeated text', '用页码区分摘要与正文中的重复句。',
                 '一份报告在摘要和实验部分各写了一次相同的结论。检索器返回实验段落时，保存的页码会把读者带到数据表附近。只查找句子本身则会停在摘要中的第一次匹配。',
                 'A report repeats the same conclusion in its abstract and experimental section. When the retriever returns the experimental passage, the stored page reference takes the reader to the data table. A text search alone would stop at the first occurrence in the abstract.'),
        ]),
    'align': dict(
        label='证据对齐', author='Zhang', year=2023, primary=True,
        title='长文档检索中的细粒度证据对齐', titleEn='Fine-Grained Evidence Alignment in Long Documents',
        summary='把检索结果中的每条结论与原文中的具体句子对齐，让读者既能找到证据所在页，也能看清哪句话支持结论。',
        pages=[
            page('摘要', 'Abstract', '先定位原文页，再寻找能支持结论的句子。',
                 'Wang 等人（2022）的页码索引能定位原文页，但同一页往往包含多条相似的结论。我们把检索结果拆成独立的陈述，再为每条陈述标出原文中提供直接支持的句子。',
                 'The page index of Wang et al. (2022) locates the source page, but a page often contains several similar claims. We split a retrieved answer into individual statements and mark the sentence that directly supports each statement in the original text.'),
            page('筛选候选句', 'Selecting candidate sentences', '从命中段落提取候选句，保留数字和单位。',
                 '我们沿用 Lin 等人（2020）的段落检索方法，将搜索范围缩小到命中的段落。随后逐句比较研究对象、指标和数值。即使两句话用词相近，单位不一致的句子也会被排除。',
                 'We use the passage retrieval method of Lin et al. (2020) to narrow the search to matching paragraphs. We then compare the subject, metric and value in each sentence. Even when the wording is similar, a candidate with a conflicting unit is discarded.'),
            page('核对证据', 'Verifying the evidence', '结合相邻句核实省略的实验条件。',
                 '我们借鉴 Chen 等人（2021）的上下文窗口，核对候选句中省略的实验条件。例如，上一句限定了测试集，下一句才给出准确率。读者会看到标出的数值和相邻的条件说明。',
                 'We adapt the context window of Chen et al. (2021) to check conditions omitted from a candidate sentence. For example, a sentence may name the test set and the next may report accuracy. Readers see the highlighted value alongside its qualifying condition.'),
        ]),
    'across': dict(
        label='跨页证据', author='Liu', year=2024, primary=False,
        title='跨页证据的检索与串联', titleEn='Linking Evidence across Page Boundaries',
        summary='把散落在相邻页面的表头、数值和条件串联起来，保留每一部分的原文位置。',
        pages=[
            page('摘要', 'Abstract', '把单句对齐扩展到跨页证据。',
                 'Zhang 等人（2023）将结论对齐到原文句子，但支持一条结论的证据有时分布在两页上。我们为每条结论保存一组有序的证据片段，使读者能按原文顺序核对各个条件。',
                 'Zhang et al. (2023) align claims with source sentences, yet the evidence for one claim can span two pages. We keep an ordered group of evidence fragments for each claim so readers can verify the conditions in their original order.'),
            page('连接相邻页', 'Connecting adjacent pages', '通过页码和表格标记确定相邻片段。',
                 '我们用 Wang 等人（2022）的页码索引找出相邻页面。如果上一页以表格结束，下一页又以同一张表的续表标记开头，系统就把前页的表头与后页的数值配对。',
                 'We identify adjacent pages with the page index of Wang et al. (2022). If a page ends in a table and the next starts with a continuation marker for that table, we pair the header on the earlier page with the values on the later page.'),
            page('恢复语境', 'Recovering context', '只在缺少必要条件时扩展阅读范围。',
                 '当命中片段省略了单位时，我们向前扩展阅读范围，直到找到对应的列标题。在示例中，表头写着“时间（秒）”，续表只显示数值。两个片段合在一起才能正确解释结果。',
                 'When a matching fragment omits a unit, we expand the reading range backwards until we find the corresponding column heading. In our example, the header reads “Time (seconds)” and the continued table shows only values. Both fragments are necessary to interpret the result.'),
        ]),
}

# Citation arrows point to prior work. In the lineage view the direction is
# reversed: each predecessor points to the study that addresses its limitation.
# The page number always refers to the later paper's own reading sample.
CITATIONS = [
    ('align', 'page', 1, '页码能把读者带到正确的一页。证据对齐在这一页内继续查找，标出直接支持结论的句子。'),
    ('align', 'passage', 2, '证据对齐先用段落检索缩小范围，再从命中的段落中筛选候选句。'),
    ('align', 'window', 3, '证据对齐借用相邻的上下文，核对单个句子里省略的实验条件。'),
    ('across', 'align', 1, '一条结论可能需要多个片段才能得到支持。跨页证据把单句对齐扩展到相邻页面。'),
    ('across', 'page', 2, '借助保留的页码，跨页检索可以判断表头和续表是否位于相邻页面。'),
    ('page', 'passage', 1, '页码定位沿用段落索引，为每个命中的段落补充返回原文的位置。'),
]
LINEAGE = [
    ('passage', 'window', 1, '单个段落常常省略前文的定义。上下文窗口沿着段落边界向前或向后展开，让读者读到完整的条件。'),
    ('passage', 'page', 1, '同一句话可能在文档里出现多次。为段落保留来源页码，可以把读者带回检索命中的那一次。'),
    ('page', 'align', 1, '一页上可能有多个相近的数字。证据对齐把定位范围从整页缩小到句子，指明每个数字支持的结论。'),
    ('align', 'across', 1, '一个句子无法同时呈现前页的表头和后页的数值。跨页检索把分散的证据连在一起，并分别保留出处。'),
]


def edge(kind, source, target, number, reason):
    paper = target if kind == 'next' else source
    excerpt = PAPERS[paper]['pages'][number - 1]['translation'].split('。')[0] + '。'
    return dict(kind=kind, source=source, target=target, paper=paper,
                page=number, reason=reason, excerpt=excerpt)


def main():
    graph = [edge('cite', *args) for args in CITATIONS]
    graph.append(edge('similar', 'across', 'window', 3,
                      '两篇论文都从命中片段向外扩展，补全被截断的语境。上下文窗口关注相邻段落，跨页证据关注页面边界。'))
    data = dict(papers=PAPERS, graph=graph, tree=[edge('next', *args) for args in LINEAGE])
    # A classic script wraps literal JSON so even file:// needs no fetch or server.
    content = '// Generated by scripts/build_site_demo.py\nconst DEMO = ' + json.dumps(
        data, ensure_ascii=False, indent=2) + ';\n'
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    OUTPUT.write_text(content, encoding='utf-8', newline='\n')
    print(f'Generated {OUTPUT.name} with {len(PAPERS)} sample papers')


if __name__ == '__main__':
    main()
