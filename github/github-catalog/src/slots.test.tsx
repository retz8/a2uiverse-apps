/**
 * Each child a Primer parent routes by its type, through the real A2UI runtime with this catalog,
 * inside the Provider: `@a2ui/react` hands a component its children as their nodes' own ids, so a
 * parent reads each child's type from the child list its model holds, and builds only its own
 * children.
 */
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import {ActionBar as PrimerActionBar} from '@primer/react';
import {A2uiSurface} from '@a2ui/react';
import {MessageProcessor, type AgentToRendererMessage} from '@a2ui/web_core/v1_0';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {CATALOG} from './catalog';
import {Provider} from './provider';

type Component = Record<string, unknown>;

/** One surface painted with these components over this data, rendered as the client renders it. */
function paint(components: Component[], data: Record<string, unknown> = {}) {
  const processor = new MessageProcessor([CATALOG], async () => {});
  processor.processMessages([
    {version: '1.0', createSurface: {surfaceId: 's', catalogId: CATALOG.id}},
    {version: '1.0', updateDataModel: {surfaceId: 's', path: '/', value: data}},
    {version: '1.0', updateComponents: {surfaceId: 's', components}},
  ] as unknown as AgentToRendererMessage[]);
  return render(
    <Provider>
      <A2uiSurface surface={processor.model.getSurface('s')!} />
    </Provider>,
  );
}

let errors: ReturnType<typeof vi.spyOn>;
beforeEach(() => {
  errors = vi.spyOn(console, 'error').mockImplementation(() => {});
});
afterEach(() => {
  cleanup();
  errors.mockRestore();
});

/** Nothing the renderer draws in place of a child it could not build. */
function expectEveryChildBuilt(container: HTMLElement) {
  expect(container.textContent).not.toMatch(/Unresolved|Unknown component|\[Loading/);
}

describe('ActionListItem', () => {
  const item = (id: string, label: string) => [
    {id, component: 'ActionListItem', children: [`${id}_lv`, `${id}_label`]},
    {id: `${id}_lv`, component: 'ActionListLeadingVisual', children: [`${id}_icon`]},
    {id: `${id}_icon`, component: 'Icon', name: 'repo'},
    {id: `${id}_label`, component: 'Text', text: label},
  ];

  it('puts its leading visual in its slot, beside the label rather than inside it', () => {
    const {container} = paint([
      {id: 'root', component: 'ActionList', children: ['pr']},
      ...item('pr', 'Pull requests'),
    ]);
    const visual = container.querySelector('[data-component="ActionList.LeadingVisual"]');
    expect(visual).not.toBeNull();
    expect(visual!.closest('[data-component="ActionList.Item.Label"]')).toBeNull();
    expectEveryChildBuilt(container);
  });

  it('does so in every instance of a template', () => {
    const {container} = paint(
      [
        {id: 'root', component: 'ActionList', children: {componentId: 'row', path: '/rows'}},
        ...item('row', 'Row'),
      ],
      {rows: [{}, {}]},
    );
    const visuals = container.querySelectorAll('[data-component="ActionList.LeadingVisual"]');
    expect(visuals).toHaveLength(2);
    for (const visual of visuals)
      expect(visual.closest('[data-component="ActionList.Item.Label"]')).toBeNull();
  });
});

describe('FormControl', () => {
  it('labels its input with its label, its caption after the input', () => {
    const {container} = paint(
      [
        {id: 'root', component: 'FormControl', children: ['label', 'caption', 'input']},
        {id: 'label', component: 'FormControlLabel', text: 'Comment'},
        {id: 'caption', component: 'FormControlCaption', text: 'Markdown is supported.'},
        {id: 'input', component: 'TextInput', value: {'@path': '/comment'}},
      ],
      {comment: ''},
    );
    const input = screen.getByLabelText('Comment');
    const caption = screen.getByText('Markdown is supported.');
    expect(input.compareDocumentPosition(caption) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(errors.mock.calls.flat().join(' ')).not.toMatch(/FormControl\.Label/);
    expectEveryChildBuilt(container);
  });
});

describe('NavListItem', () => {
  it('nests its sub-navigation, each sub-item built', () => {
    const {container} = paint([
      {id: 'root', component: 'NavList', children: ['item']},
      {id: 'item', component: 'NavListItem', children: ['item_label', 'sub']},
      {id: 'item_label', component: 'Text', text: 'Settings'},
      {id: 'sub', component: 'NavListSubNav', children: ['sub_item']},
      {id: 'sub_item', component: 'NavListItem', href: '#profile', children: ['sub_label']},
      {id: 'sub_label', component: 'Text', text: 'Profile'},
    ]);
    // The item opens and closes its sub-navigation, which lists the sub-item under it.
    expect(screen.getByText('Settings').closest('[aria-expanded]')).not.toBeNull();
    const profile = screen.getByText('Profile');
    expect(profile.closest('li')?.parentElement?.closest('li')).not.toBeNull();
    expectEveryChildBuilt(container);
  });
});

describe('TreeViewItem', () => {
  it('shows its leading visual with the icon built inside', () => {
    const {container} = paint([
      {id: 'root', component: 'TreeView', children: ['dir'], accessibility: {label: 'Files'}},
      {id: 'dir', component: 'TreeViewItem', children: ['dir_lv', 'dir_label']},
      {id: 'dir_lv', component: 'TreeViewLeadingVisual', child: 'dir_icon', label: 'Folder'},
      {id: 'dir_icon', component: 'Icon', name: 'repo'},
      {id: 'dir_label', component: 'Text', text: 'src'},
    ]);
    const icon = screen.getByRole('treeitem').querySelector('svg');
    expect(icon).not.toBeNull();
    // In the item's visual slot, ahead of its text rather than inside it.
    expect(icon!.closest('[class*="TreeViewItemVisual"]')).not.toBeNull();
    expect(icon!.closest('[class*="TreeViewItemContentText"]')).toBeNull();
    expectEveryChildBuilt(container);
  });
});

describe('SelectPanel', () => {
  it('lists its items, each with its visual', () => {
    const {container} = paint(
      [
        {
          id: 'root',
          component: 'SelectPanel',
          anchor: 'anchor',
          open: true,
          title: 'Labels',
          children: ['bug', 'docs'],
        },
        {id: 'anchor', component: 'Button', child: 'anchor_text', action: {event: {name: 'pick'}}},
        {id: 'anchor_text', component: 'Text', text: 'Pick labels'},
        {id: 'bug', component: 'SelectPanelItem', text: 'bug', leadingVisual: 'bug_icon'},
        {id: 'bug_icon', component: 'Icon', name: 'bug'},
        {id: 'docs', component: 'SelectPanelItem', text: 'documentation'},
      ],
      {},
    );
    const bug = screen.getByText('bug');
    expect(screen.getByText('documentation')).toBeInTheDocument();
    expect(bug.closest('li')?.querySelector('svg')).not.toBeNull();
    expectEveryChildBuilt(container);
  });

  it('lists one item for each row of a template, each read in its own row', () => {
    const {container} = paint(
      [
        {
          id: 'root',
          component: 'SelectPanel',
          anchor: 'anchor',
          open: true,
          title: 'Labels',
          children: {componentId: 'row', path: '/labels'},
        },
        {id: 'anchor', component: 'Button', child: 'anchor_text', action: {event: {name: 'pick'}}},
        {id: 'anchor_text', component: 'Text', text: 'Pick labels'},
        {
          id: 'row',
          component: 'SelectPanelItem',
          text: {'@path': 'name'},
          selected: {'@path': 'picked'},
          leadingVisual: 'row_icon',
        },
        {id: 'row_icon', component: 'Icon', name: 'tag'},
      ],
      {
        labels: [
          {name: 'bug', picked: true},
          {name: 'documentation', picked: false},
        ],
      },
    );
    const bug = screen.getByText('bug').closest('li')!;
    const docs = screen.getByText('documentation').closest('li')!;
    expect(bug.getAttribute('aria-selected')).toBe('true');
    expect(docs.getAttribute('aria-selected')).toBe('false');
    expect(bug.querySelector('svg')).not.toBeNull();
    expect(docs.querySelector('svg')).not.toBeNull();
    expectEveryChildBuilt(container);
  });
});

describe('ActionMenu', () => {
  it('takes its button as the anchor that opens it', () => {
    const {container} = paint([
      {id: 'root', component: 'ActionMenu', children: ['button', 'overlay']},
      {id: 'button', component: 'ActionMenuButton', child: 'button_text'},
      {id: 'button_text', component: 'Text', text: 'Options'},
      {id: 'overlay', component: 'ActionMenuOverlay', children: ['list']},
      {id: 'list', component: 'ActionList', children: ['copy']},
      {id: 'copy', component: 'ActionListItem', children: ['copy_label']},
      {id: 'copy_label', component: 'Text', text: 'Copy link'},
    ]);
    // Primer wires the anchor on the element around the button.
    const anchor = screen.getByRole('button', {name: 'Options'}).closest('[aria-haspopup="true"]');
    expect(anchor).not.toBeNull();
    fireEvent.click(anchor!);
    expect(screen.getByText('Copy link')).toBeInTheDocument();
    expectEveryChildBuilt(container);
  });
});

describe('ActionBarMenu', () => {
  it('shows a trailing visual that names an icon as the icon, and one that is text as text', () => {
    const {container} = paint([
      {id: 'root', component: 'ActionBar', children: ['menu'], accessibility: {label: 'Tools'}},
      {
        id: 'menu',
        component: 'ActionBarMenu',
        icon: 'menu_icon',
        accessibility: {label: 'More'},
        items: [
          {label: 'Pin', trailingVisual: 'pin_icon'},
          {label: 'Copy', trailingVisual: '⌘C'},
        ],
      },
      {id: 'menu_icon', component: 'Icon', name: 'kebab-horizontal'},
      {id: 'pin_icon', component: 'Icon', name: 'pin'},
    ]);
    fireEvent.click(screen.getByRole('button', {name: 'More'}));
    const menu = screen.getByRole('menu');
    const pin = within(menu).getByText('Pin').closest('li')!;
    expect(pin.querySelector('svg')).not.toBeNull();
    expect(within(menu).getByText('⌘C')).toBeInTheDocument();
    expect(menu.textContent).not.toMatch(/a2ui-n\d|pin-icon/);
    expectEveryChildBuilt(container);
  });

  it('shows the icon of an entry inside a submenu', () => {
    paint([
      {id: 'root', component: 'ActionBar', children: ['menu'], accessibility: {label: 'Tools'}},
      {
        id: 'menu',
        component: 'ActionBarMenu',
        icon: 'menu_icon',
        accessibility: {label: 'More'},
        items: [{label: 'Move', items: [{label: 'Archive', leadingVisual: 'archive_icon'}]}],
      },
      {id: 'menu_icon', component: 'Icon', name: 'kebab-horizontal'},
      {id: 'archive_icon', component: 'Icon', name: 'archive'},
    ]);
    fireEvent.click(screen.getByRole('button', {name: 'More'}));
    fireEvent.click(within(screen.getByRole('menu')).getByText('Move'));
    const archive = screen.getByText('Archive').closest('li')!;
    expect(archive.querySelector('svg')).not.toBeNull();
    expect(archive.textContent).not.toMatch(/Unresolved/);
  });

  it('shows a top-level trailing visual that is text as that text', () => {
    const {container} = paint([
      {id: 'root', component: 'ActionBar', children: ['menu'], accessibility: {label: 'Tools'}},
      {
        id: 'menu',
        component: 'ActionBarMenu',
        icon: 'menu_icon',
        accessibility: {label: 'More'},
        items: [{label: 'Copy', trailingVisual: '⌘C'}],
      },
      {id: 'menu_icon', component: 'Icon', name: 'kebab-horizontal'},
    ]);
    fireEvent.click(screen.getByRole('button', {name: 'More'}));
    const copy = within(screen.getByRole('menu')).getByText('Copy').closest('li')!;
    expect(within(copy).getByText('⌘C')).toBeInTheDocument();
    expect(copy.querySelector('svg')).toBeNull();
    expectEveryChildBuilt(container);
  });

  it('hands Primer an overflow icon written none as none', () => {
    // Primer draws the overflow icon only once the bar is too narrow for the menu, which takes a
    // real layout, so what the menu hands Primer is what is read.
    const menu = vi.spyOn(PrimerActionBar.Menu as unknown as {render: () => unknown}, 'render');
    paint([
      {id: 'root', component: 'ActionBar', children: ['menu'], accessibility: {label: 'Tools'}},
      {
        id: 'menu',
        component: 'ActionBarMenu',
        icon: 'menu_icon',
        accessibility: {label: 'More'},
        overflowIcon: 'none',
        items: [{label: 'Copy'}],
      },
      {id: 'menu_icon', component: 'Icon', name: 'kebab-horizontal'},
    ]);
    expect(menu).toHaveBeenCalled();
    expect(menu.mock.lastCall?.[0]).toMatchObject({overflowIcon: 'none'});
    menu.mockRestore();
  });
});
