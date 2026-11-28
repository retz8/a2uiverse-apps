import {createComponentImplementation} from '@a2ui/react';
import {DividerApi} from './divider.schema.js';

export function DividerView() {
  return <hr className="lc-divider" />;
}

export const Divider = createComponentImplementation(DividerApi, () => <DividerView />);
