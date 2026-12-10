/**
 * Creates the "Web Application Evaluation" form in Google Forms
 * (same questions, sections and conditional logic as the Kobo form).
 *
 * How to use it:
 *   1. Go to https://script.google.com  ->  New project
 *   2. Delete the code in the editor, paste ALL this file, click Save (disk icon)
 *   3. Choose the function "createEvaluationForm" and click Run
 *   4. Accept the authorizations (your Google account)
 *   5. Open "Execution log": you get the link to share and the link to edit the form
 */
function createEvaluationForm() {
  var form = FormApp.create('Web Application Evaluation');
  form.setDescription(
    "This form collects users' feedback on the web application developed as part of the Data Collection exam project. " +
    "Its purpose is to assess the quality of the interface, the usefulness and reliability of its features " +
    "(data scraping, download of raw data, data dashboard and access to the forms), any issues encountered, " +
    "and overall user satisfaction, in order to identify ways to improve the application. " +
    "Filling in the form takes about 5 to 10 minutes.");
  form.setProgressBar(true);
  form.setConfirmationMessage('Thank you for your valuable feedback! Your comments will help us improve the application.');

  var agreement = ['Strongly disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly agree'];

  // ---------------- SECTION 1: Evaluator information (first page)
  form.addSectionHeaderItem().setTitle('Section 1: Evaluator information');
  form.addDateItem().setTitle('Evaluation date').setRequired(true);
  form.addTextItem().setTitle('Your name (optional)').setRequired(false);
  var role = form.addMultipleChoiceItem().setTitle('Your role / profession').setRequired(true);

  // page shown only if role = Other
  var pageOther = form.addPageBreakItem().setTitle('Section 1: Evaluator information (other profession)');
  form.addTextItem().setTitle('Other profession').setRequired(true);

  var pageDevice = form.addPageBreakItem().setTitle('Section 1: Evaluator information (use of the application)');
  form.addMultipleChoiceItem().setTitle('How did you access the application?')
      .setChoiceValues(['Computer', 'Tablet', 'Smartphone']).setRequired(true);
  var firstTime = form.addMultipleChoiceItem().setTitle('Is this your first time using the application?').setRequired(true);

  // page shown only if first time = No
  var pageTimes = form.addPageBreakItem().setTitle('Section 1: Evaluator information (previous use)');
  form.addMultipleChoiceItem().setTitle('How many times have you used it before?')
      .setChoiceValues(['2 to 3 times', '4 to 5 times', 'More than 5 times']).setRequired(false);

  // ---------------- SECTION 2: First impression and interface
  var page2 = form.addPageBreakItem().setTitle('Section 2: First impression and interface')
      .setHelpText('Response scale: Strongly disagree / Disagree / Neutral / Agree / Strongly agree');
  ['The interface is attractive and well designed',
   'The application is easy to navigate',
   'Menus and buttons are clearly labeled',
   'The application loads quickly',
   'The application works well on my device'].forEach(function (q) {
    form.addMultipleChoiceItem().setTitle(q).setChoiceValues(agreement).setRequired(true);
  });

  // ---------------- SECTION 3: Features and performance
  form.addPageBreakItem().setTitle('Section 3: Features and performance');
  form.addCheckboxItem().setTitle('Which features did you test?')
      .setChoiceValues(['Data collection (scraping)', 'Download', 'Filling in the form', 'Data dashboard'])
      .setRequired(true);
  form.addSectionHeaderItem().setTitle('Response scale: Strongly disagree / Disagree / Neutral / Agree / Strongly agree');
  ['The features meet my needs',
   'The features are easy to use',
   'The results provided are accurate',
   'The application helps me complete my tasks efficiently',
   'The instructions and help are clear and useful'].forEach(function (q) {
    form.addMultipleChoiceItem().setTitle(q).setChoiceValues(agreement).setRequired(true);
  });

  // ---------------- SECTION 4: Issues encountered
  form.addPageBreakItem().setTitle('Section 4: Issues encountered');
  var problems = form.addMultipleChoiceItem().setTitle('Did you encounter any problems or errors?').setRequired(true);

  // page shown only if problems = Yes
  var pageProblems = form.addPageBreakItem().setTitle('Section 4: Issues encountered (details)');
  form.addCheckboxItem().setTitle('What type(s) of problem(s)?')
      .setChoiceValues(['Loading error', 'Display issue', 'Non-working feature', 'Data loss',
                        'Slow performance', 'Confusing interface', 'Other']).setRequired(false);
  form.addParagraphTextItem().setTitle('Please describe the problem(s) in detail').setRequired(false);

  // ---------------- SECTION 5: Overall satisfaction
  var page5 = form.addPageBreakItem().setTitle('Section 5: Overall satisfaction')
      .setHelpText('Satisfaction level (calculated from the rating): 9-10 = Excellent, 7-8 = Very good, ' +
                   '5-6 = Good, 3-4 = Fair, 0-2 = Poor.');
  form.addScaleItem().setTitle('Overall rating of the application')
      .setHelpText('Integer from 0 to 10').setBounds(0, 10).setLabels('0', '10').setRequired(true);
  form.addMultipleChoiceItem().setTitle('Would you recommend this application?')
      .setChoiceValues(['Yes, definitely', 'Yes, probably', 'Maybe', 'Probably not', 'No']).setRequired(true);
  form.addMultipleChoiceItem().setTitle('Would you use this application again?')
      .setChoiceValues(['Yes, regularly', 'Yes, occasionally', 'Maybe', 'Probably not', 'No']).setRequired(true);

  // ---------------- SECTION 6: Suggestions for improvement
  form.addPageBreakItem().setTitle('Section 6: Suggestions for improvement');
  form.addParagraphTextItem().setTitle('What are the main strengths of this application?').setRequired(true);
  form.addParagraphTextItem().setTitle('What could be improved?').setRequired(true);
  form.addParagraphTextItem().setTitle('What missing features would you like to see added?').setRequired(false);
  form.addParagraphTextItem().setTitle('Additional comments or suggestions').setRequired(false);
  form.addSectionHeaderItem().setTitle('Thank you for your valuable feedback! Your comments will help us improve the application.');

  // ---------------- CONDITIONAL LOGIC (go to a section depending on the answer)
  var roles = ['Student', 'Teacher', 'Researcher', 'Data analyst', 'Developer', 'Project manager'];
  var roleChoices = roles.map(function (r) { return role.createChoice(r, pageDevice); });
  roleChoices.push(role.createChoice('Other', pageOther));
  role.setChoices(roleChoices);

  firstTime.setChoices([firstTime.createChoice('Yes', page2), firstTime.createChoice('No', pageTimes)]);
  problems.setChoices([problems.createChoice('Yes', pageProblems), problems.createChoice('No', page5)]);

  // ---------------- RESPONSES SPREADSHEET + calculated "Satisfaction level"
  try {
    var ss = SpreadsheetApp.create('Web Application Evaluation (responses)');
    form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
    SpreadsheetApp.flush();
    Utilities.sleep(3000);
    var sheet = SpreadsheetApp.openById(ss.getId()).getSheets().filter(function (s) {
      return s.getFormUrl() !== null;
    })[0];
    var headers = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
    var col = headers.indexOf('Overall rating of the application') + 1;
    var letter = sheet.getRange(1, col).getA1Notation().replace('1', '');
    var newCol = sheet.getLastColumn() + 1;
    sheet.getRange(1, newCol).setFormula(
      '={"Satisfaction level"; ARRAYFORMULA(IF(' + letter + '2:' + letter + '="", "", ' +
      'IF(' + letter + '2:' + letter + '>=9, "Excellent", IF(' + letter + '2:' + letter + '>=7, "Very good", ' +
      'IF(' + letter + '2:' + letter + '>=5, "Good", IF(' + letter + '2:' + letter + '>=3, "Fair", "Poor"))))))}');
    Logger.log('Responses spreadsheet: ' + ss.getUrl());
  } catch (e) {
    Logger.log('The form is created, but the responses spreadsheet step failed: ' + e);
  }

  // anyone can answer (not only people of your school), and the form is published
  try { form.setRequireLogin(false); } catch (e) { }
  try { form.setPublished(true); } catch (e) { }
  form.setAcceptingResponses(true);

  Logger.log('Link to share (put it in the app): ' + form.getPublishedUrl());
  Logger.log('Link to edit the form: ' + form.getEditUrl());
}
