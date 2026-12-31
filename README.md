### PDFCraft tooling for live light document augmentation

This is a workflow with included toolkit of helpers, and functions using
PDFcraft editing, read & write tools to assist in lite-editing of pdfs (optimal for resume tweaks, low Levenshtein Distance applications, etc. in Python, precursor for agentic harness.

                                                                        PDF Craft
                                              
                                                         |MCP | FILE | MEMORY | READ,WRITE & REPLACE
                                                         ===========================================
                                ASSUMES: 
                                WORK/your_resume.pdf -- 
                                ========================
                                ` bash python pdfcraft_tool.py
                                  [Dialogue, asks for title --> enter your file name or new file name]
                                  [Dialogue, asks for Page --> Paragraph/line ---> "Your edit" --> Underline section? [Y/N] Y: "Re-enter underlined section"]
          
                                  Generated File
                                  ==========================
                      
                                


1. Locate file to edit, address the lines/paragraphs in document, and reconcile pages (if any)
2. Enter the edits written by you or AI hand-offs and exporting of the .pdf replacement.
